#!/usr/bin/env python3
"""
pipeline.py — Unified Smart Glasses Launcher (Edge Client)
==========================================================
Runs the edge subsystems concurrently as subprocesses:
  OLED  — BLE GATT server for the OLED display
  MICs  — Audio capture → DOA → beamformer → noise reduction → WS stream
  PiCam — Pi camera bridge (sends frames to Backend ASL server + MJPEG stream)

Usage:
  python3 pipeline.py --server-ip 192.168.1.X

Options:
  --server-ip IP    IP address of the backend server (Required unless --no-asl)
  --no-asl          Skip PiCam subsystem (no ASL streaming)
  --asl-opencv      Use OpenCV webcam instead of rpicam-vid

Stop with Ctrl+C — all children are terminated cleanly.
"""

import subprocess
import sys
import os
import time
import argparse
import socket

BASE = os.path.dirname(os.path.abspath(__file__))

Service = dict[str, str | list[str]]

SERVICES: dict[str, Service] = {
    "OLED":  {
        "path":   os.path.join(BASE, "OLED", "OLED.py"),
        "python": sys.executable,
    },
    "MICs":  {
        "path":   os.path.join(BASE, "NoiseCancelling", "main.py"),
        "python": sys.executable,
    },
    "PiCam": {
        "path":   os.path.join(BASE, "PiCam", "pi_cam_client.py"),
        "python": sys.executable,
        "args":   ["--cam", "rpicam"],
    },
}


def get_local_ip() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


LOCAL_IP = get_local_ip()

SERVICE_INFO: dict[str, tuple[str, str]] = {
    "OLED":  ("BLE display server",   ""),
    "MICs":  ("Audio → WS stream",    "ws://0.0.0.0:8765"),
    "PiCam": ("Pi cam → ASL + MJPEG", "http://0.0.0.0:5000"),
}

procs:        dict[str, subprocess.Popen] = {}
launch_times: dict[str, float]            = {}

GRACE_PERIOD = 3    # seconds — crashes faster than this are not retried
MAX_RESTARTS = 3


def resolve(args: argparse.Namespace) -> dict[str, Service]:
    selected: dict[str, Service] = {}

    selected["OLED"] = SERVICES["OLED"]
    selected["MICs"] = SERVICES["MICs"]

    cam_mode = "opencv" if args.asl_opencv else "rpicam"

    if args.no_asl:
        pass  # skip PiCam
    elif args.server_ip:
        selected["PiCam"] = {
            "path":   SERVICES["PiCam"]["path"],
            "python": sys.executable,
            "args":   ["--cam", cam_mode, "--server", f"ws://{args.server_ip}:8001/ws"],
        }
    else:
        print("Error: --server-ip is required unless --no-asl is specified.")
        print("Example: python3 pipeline.py --server-ip 192.168.1.12")
        sys.exit(1)

    return selected


BOX_W = 56


def pad(s: str) -> str:
    return s + " " * max(0, BOX_W - len(s))


def _launch(name: str, svc: Service) -> bool:
    """Spawn one service. Returns True on success."""
    script = svc["path"]
    python = svc["python"]

    if not os.path.isfile(script):
        print(f"  ✗  {name:<5}  FAILED: script not found: {script}")
        return False
    if not os.path.isfile(python):
        print(f"  ✗  {name:<5}  FAILED: python not found: {python}")
        return False

    cmd = [python, script] + list(svc.get("args", []))
    try:
        procs[name]        = subprocess.Popen(cmd, stdout=subprocess.DEVNULL,
                                              stderr=None, env={**os.environ})
        launch_times[name] = time.monotonic()
        print(f"  ✓  {name:<5}  (PID {procs[name].pid})")
        return True
    except Exception as e:
        print(f"  ✗  {name:<5}  FAILED: {e}")
        return False


def start_all(selected: dict[str, Service]):
    print()
    print(f"  ╔{'═' * BOX_W}╗")
    print(f"  ║{pad('           Smart Glasses — Starting All              ')}║")
    print(f"  ╠{'═' * BOX_W}╣")
    for name in selected:
        desc, addr = SERVICE_INFO.get(name, ("", ""))
        local_addr = addr.replace("0.0.0.0", LOCAL_IP) if addr else ""
        line = f"  {name:<5}  {desc}"
        if local_addr:
            line += f"  {local_addr}"
        print(f"  ║{pad(line)}║")
    print(f"  ╚{'═' * BOX_W}╝")
    print()

    for name, svc in selected.items():
        _launch(name, svc)

    if not procs:
        print("  ✗  No services started. Exiting.")
        sys.exit(1)

    print()
    print("  ►  Press Ctrl+C to stop all services")
    print()


def stop_all():
    print()
    print("  ╔════════════════════════════════════════╗")
    print("  ║     Shutting down all systems …        ║")
    print("  ╚════════════════════════════════════════╝")

    for name, p in procs.items():
        try:
            p.terminate()
            print(f"  ✕  {name}  SIGTERM")
        except Exception:
            pass

    try:
        deadline = time.monotonic() + 5.0
        for name, p in procs.items():
            remaining = deadline - time.monotonic()
            if remaining > 0:
                try:
                    p.wait(timeout=remaining)
                    print(f"  ✓  {name}  stopped")
                    continue
                except subprocess.TimeoutExpired:
                    pass
            try:
                p.kill()
                print(f"  ✕  {name}  SIGKILL (forced)")
            except Exception:
                pass
            p.wait()
            print(f"  ✓  {name}  stopped")
    except KeyboardInterrupt:
        print("\n  ✕  Force quit detected. Killing remaining processes...")
        for name, p in procs.items():
            try:
                p.kill()
            except Exception:
                pass

    print()
    print("  ✓  All systems stopped.")
    print()


def monitor(selected: dict[str, Service]):
    restarts: dict[str, int] = {name: 0 for name in procs}

    while True:
        time.sleep(2)
        all_dead = True

        for name, p in list(procs.items()):
            rc = p.poll()
            if rc is None:
                all_dead = False
                continue

            # Process has exited
            uptime = time.monotonic() - launch_times.get(name, 0)
            print(f"  ✗  {name}  exited (rc={rc}, uptime={uptime:.1f}s)")

            if uptime < GRACE_PERIOD:
                # Crashed immediately — almost certainly a bad import or config.
                # Retrying will just spam the same error. Give up now.
                print(f"  ✗  {name}  crashed in <{GRACE_PERIOD}s — dependency/config error."
                      f" Fix the error above and restart pipeline.py.")
                restarts[name] = MAX_RESTARTS  # mark exhausted so we don't retry

            elif restarts[name] < MAX_RESTARTS:
                restarts[name] += 1
                print(f"  ↺  {name}  restarting (attempt {restarts[name]}/{MAX_RESTARTS}) ...")
                if _launch(name, selected[name]):
                    all_dead = False
                    continue
            else:
                print(f"  ✗  {name}  exceeded max restarts ({MAX_RESTARTS}), giving up.")

        if all_dead:
            print()
            print("  ✗  All services have exited. Shutting down.")
            break


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Unified Smart Glasses Launcher (Edge Client)")
    parser.add_argument("--server-ip",  default=None, metavar="IP",
                        help="IP address of the backend server (Required unless --no-asl)")
    parser.add_argument("--no-asl",     action="store_true",
                        help="Skip PiCam subsystem (no ASL streaming)")
    parser.add_argument("--asl-opencv", action="store_true",
                        help="Use OpenCV webcam instead of rpicam-vid for ASL")
    args = parser.parse_args()

    selected = resolve(args)
    start_all(selected)

    try:
        monitor(selected)
    except KeyboardInterrupt:
        stop_all()
        sys.exit(0)