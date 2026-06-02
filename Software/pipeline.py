#!/usr/bin/env python3
"""
pipeline.py — Unified Smart Glasses Launcher
=============================================
Runs all subsystems concurrently as subprocesses:
  OLED  — BLE GATT server for the OLED display
  MICs  — Audio capture → DOA → beamformer → noise reduction → WS stream
  ASL   — Arabic Sign Language prediction server on port 8001
  PiCam — Pi camera bridge (sends frames to ASL server + MJPEG stream)

Usage:
  python3 pipeline.py                         # All services on Pi
  python3 pipeline.py --asl-remote 192.168.1.X # ASL on laptop, PiCam→laptop

Options:
  --no-asl          Skip ASL subsystems
  --asl-opencv      Use OpenCV webcam instead of rpicam-vid
  --asl-remote IP   Run PiCam pointing to remote ASL server IP (laptop)

Stop with Ctrl+C — all children are terminated cleanly.
"""

import subprocess
import sys
import os
import time
import argparse

BASE = os.path.dirname(os.path.abspath(__file__))
ASL_DIR = os.path.join(BASE, "ASL-Server")
VENV_PYTHON = os.path.join(ASL_DIR, "venv", "bin", "python")

Service = dict[str, str | list[str]]

SERVICES: dict[str, Service] = {
    "OLED": {"path": os.path.join(BASE, "OLED", "OLED.py"), "python": sys.executable},
    "MICs": {"path": os.path.join(BASE, "NoiseCancelling", "Reducer-Connector", "main.py"), "python": sys.executable},
    "ASL":  {"path": os.path.join(ASL_DIR, "asl_server.py"), "python": VENV_PYTHON},
    "PiCam": {"path": os.path.join(ASL_DIR, "pi_cam_client.py"), "python": VENV_PYTHON, "args": ["--cam", "rpicam"]},
}

HEADERS: dict[str, str] = {
    "OLED":  "BLE display server",
    "MICs":  "Audio pipeline + WebSocket",
    "ASL":   "ASL prediction server on http://0.0.0.0:8001",
    "PiCam": "Pi camera → ASL server + MJPEG on :5000",
}

procs: dict[str, subprocess.Popen] = {}


def resolve(args: argparse.Namespace) -> dict[str, Service]:
    selected = {name: svc for name, svc in SERVICES.items() if name not in ("ASL", "PiCam")}
    if args.asl_remote:
        cam_mode = "opencv" if args.asl_opencv else "rpicam"
        selected["PiCam"] = {"path": SERVICES["PiCam"]["path"], "python": sys.executable, "args": ["--cam", cam_mode, "--server", f"ws://{args.asl_remote}:8001/ws"]}
    elif not args.no_asl:
        selected["ASL"] = SERVICES["ASL"]
        cam_mode = "opencv" if args.asl_opencv else "rpicam"
        selected["PiCam"] = {**SERVICES["PiCam"], "args": ["--cam", cam_mode]}
    return selected


def start_all(selected: dict[str, Service]):
    print()
    print("  ╔════════════════════════════════════════╗")
    print("  ║     Smart Glasses — Starting All       ║")
    print("  ╠════════════════════════════════════════╣")
    for name in selected:
        print(f"  ║  {name:<5}  {HEADERS[name]:<32}║")
    print("  ╚════════════════════════════════════════╝")
    print()

    env = {**os.environ}
    for name, svc in selected.items():
        cmd = [svc["python"], svc["path"]] + list(svc.get("args", []))
        try:
            procs[name] = subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                env=env,
            )
            print(f"  ✓  {name:<5}  (PID {procs[name].pid})")
        except Exception as e:
            print(f"  ✗  {name:<5}  FAILED: {e}")

    print()
    print("  ►  Press Ctrl+C to stop all services")
    print()


def stop_all():
    print()
    print("  ╔════════════════════════════════════════╗")
    print("  ║     Shutting down all systems …        ║")
    print("  ╚════════════════════════════════════════╝")

    # Phase 1 — SIGTERM
    for name, p in procs.items():
        try:
            p.terminate()
            print(f"  ✕  {name}  SIGTERM")
        except Exception:
            pass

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

        # Phase 2 — SIGKILL
        try:
            p.kill()
            print(f"  ✕  {name}  SIGKILL (forced)")
        except Exception:
            pass
        p.wait()
        print(f"  ✓  {name}  stopped")

    print()
    print("  ✓  All systems stopped.")
    print()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Unified Smart Glasses Launcher")
    parser.add_argument("--no-asl", action="store_true", help="Skip ASL subsystems")
    parser.add_argument("--asl-opencv", action="store_true", help="Use OpenCV webcam instead of rpicam-vid for ASL")
    parser.add_argument("--asl-remote", default=None, help="Run PiCam pointing to remote ASL server IP (laptop)")
    args = parser.parse_args()

    selected = resolve(args)
    start_all(selected)

    try:
        for p in procs.values():
            p.wait()
    except KeyboardInterrupt:
        stop_all()
        sys.exit(0)
