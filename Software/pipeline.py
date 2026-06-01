#!/usr/bin/env python3
"""
pipeline.py — Unified Smart Glasses Launcher
=============================================
Runs all three subsystems concurrently as subprocesses:
  OLED  — BLE GATT server for the OLED display
  CAM   — Flask MJPEG video stream server on port 5000
  MICs  — Audio capture → DOA → beamformer → noise reduction → WS stream

Usage:
  python3 pipeline.py

Stop with Ctrl+C — all children are terminated cleanly.
"""

import subprocess
import sys
import os
import time

BASE = os.path.dirname(os.path.abspath(__file__))

SCRIPTS = {
    "OLED": os.path.join(BASE, "OLED", "OLED.py"),
    "CAM":  os.path.join(BASE, "CAM", "CAM.py"),
    "MICs": os.path.join(BASE, "NoiseCancelling", "Reducer-Connector", "main.py"),
}

HEADERS = {
    "OLED": "BLE display server",
    "CAM":  "Video stream on http://PI-IP:5000",
    "MICs": "Audio pipeline + WebSocket",
}

procs: dict[str, subprocess.Popen] = {}


def start_all():
    print()
    print("  ╔════════════════════════════════════════╗")
    print("  ║     Smart Glasses — Starting All       ║")
    print("  ╠════════════════════════════════════════╣")
    for name in SCRIPTS:
        print(f"  ║  {name:<4}  {HEADERS[name]:<32}║")
    print("  ╚════════════════════════════════════════╝")
    print()

    for name, path in SCRIPTS.items():
        try:
            procs[name] = subprocess.Popen(
                [sys.executable, path],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            print(f"  ✓  {name}  (PID {procs[name].pid})")
        except Exception as e:
            print(f"  ✗  {name}  FAILED: {e}")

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
    start_all()

    try:
        for p in procs.values():
            p.wait()
    except KeyboardInterrupt:
        stop_all()
        sys.exit(0)
