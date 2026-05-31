#!/usr/bin/env python3
"""
pipeline.py — Unified Smart Glasses Launcher
=============================================
Runs all three subsystems concurrently as subprocesses:
  OLED  — BLE GATT server for the OLED display
  CAM   — Flask MJPEG video stream server on port 5000
  MICs  — Audio capture → DOA → beamformer → noise reduction → BT stream

Usage:
  python3 pipeline.py

Stop with Ctrl+C (SIGINT) — all children are terminated cleanly.
"""

import subprocess
import signal
import sys
import os
import time
import threading

BASE = os.path.dirname(os.path.abspath(__file__))

SCRIPTS = {
    "OLED": os.path.join(BASE, "OLED", "OLED.py"),
    "CAM":  os.path.join(BASE, "CAM", "CAM.py"),
    "MICs": os.path.join(BASE, "NoiseCancelling", "Reducer-Connector", "main.py"),
}

procs: dict[str, subprocess.Popen] = {}


def _pipe_reader(proc: subprocess.Popen, label: str):
    for line in iter(proc.stdout.readline, b""):
        sys.stdout.write(f"[{label}] {line.decode(errors='replace').rstrip()}\n")
        sys.stdout.flush()


def start_all():
    print()
    print("  ╔══════════════════════════════════════════════════╗")
    print("  ║     Smart Glasses — All Systems Starting         ║")
    print("  ║                                                 ║")
    print("  ║  OLED  — BLE display server                      ║")
    print("  ║  CAM   — Video stream on http://PI-IP:5000       ║")
    print("  ║  MICs  — Audio pipeline + Bluetooth RFCOMM       ║")
    print("  ╚══════════════════════════════════════════════════╝")
    print()

    for name, path in SCRIPTS.items():
        try:
            procs[name] = subprocess.Popen(
                [sys.executable, path],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
            )
            print(f"  [{name}] PID {procs[name].pid}  started")
        except Exception as e:
            print(f"  [{name}] FAILED: {e}")

    for name, p in procs.items():
        t = threading.Thread(target=_pipe_reader, args=(p, name), daemon=True)
        t.start()


def stop_all(sig=None, frame=None):
    print("\n  ✕  Shutting down all systems ...")
    for name, p in procs.items():
        print(f"  [{name}] terminating PID {p.pid}")
        p.terminate()

    deadline = time.monotonic() + 5.0
    for name, p in procs.items():
        remaining = deadline - time.monotonic()
        if remaining > 0:
            try:
                p.wait(timeout=remaining)
            except subprocess.TimeoutExpired:
                print(f"  [{name}] killing (timeout)")
                p.kill()
                p.wait()
        else:
            p.kill()
            p.wait()
        print(f"  [{name}] stopped")
    print("  ✓  All systems stopped.")
    sys.exit(0)


if __name__ == "__main__":
    signal.signal(signal.SIGINT, stop_all)
    signal.signal(signal.SIGTERM, stop_all)

    start_all()

    try:
        for p in procs.values():
            p.wait()
    except KeyboardInterrupt:
        stop_all()
