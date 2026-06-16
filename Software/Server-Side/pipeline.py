#!/usr/bin/env python3
"""
pipeline.py — Server-Side Launcher
===================================
Runs all server subsystems:
  Sign2Speech-Server   — Arabic Sign Language prediction (port 8001)
  Speech2Text-Server   — Whisper speech-to-text (port 3000, WS)

Usage:
  python3 pipeline.py
"""

import subprocess
import sys
import os
import time
import socket

BASE = os.path.dirname(os.path.abspath(__file__))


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


def load_env(path: str):
    """Source a .env file into the process environment."""
    if not os.path.isfile(path):
        return
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            os.environ.setdefault(key.strip(), val.strip().strip("\"'"))


# Load .env from Sign2Speech-Server so GEMINI_API_KEY is available
load_env(os.path.join(BASE, "Sign2Speech-Server", ".env"))

def get_whisper_model() -> str:
    index_ts = os.path.join(BASE, "Speech2Text-Server", "server", "src", "index.ts")
    try:
        with open(index_ts) as f:
            for line in f:
                m = __import__("re").search(r'transcriber\.init\("([^"]+)"\)', line)
                if m:
                    return m.group(1)
    except Exception:
        pass
    return "unknown"


STT_MODEL = get_whisper_model()

SERVICES: dict[str, dict[str, str]] = {
    "ASL": {
        "name": "Sign2Speech-Server",
        "path": os.path.join(BASE, "Sign2Speech-Server", "asl_server.py"),
        "python": os.path.join(BASE, "Sign2Speech-Server", "venv", "bin", "python"),
        "port": "8001",
        "proto": "http",
        "desc": "ASL prediction",
    },
    "STT": {
        "name": "Speech2Text-Server",
        "cwd": os.path.join(BASE, "Speech2Text-Server"),
        "cmd": "bun",
        "port": "3000",
        "proto": "ws",
        "desc": f"Whisper STT ({STT_MODEL})",
    },
}

procs: dict[str, subprocess.Popen] = {}

BOX_W = 54

def pad(s: str) -> str:
    return s + " " * (BOX_W - len(s))

def start_all():
    print()
    print(f"  ╔{'═' * BOX_W}╗")
    print(f"  ║{pad('           Server-Side — Starting All            ')}║")
    print(f"  ╠{'═' * BOX_W}╣")
    for name in SERVICES:
        svc = SERVICES[name]
        port = svc["port"]
        proto = svc["proto"]
        desc = svc.get("desc", "")
        print(f"  ║{pad(f'  {name:<5}  {desc}')}║")
        print(f"  ║{pad(f'  {name:<5}  {proto}://{LOCAL_IP}:{port}')}║")
    print(f"  ╚{'═' * BOX_W}╝")
    print()

    for name, svc in SERVICES.items():
        if "cmd" in svc:
            cmd = [svc["cmd"], "run", "dev"]
        else:
            cmd = [svc["python"], svc["path"]]
        try:
            log_path = os.path.join(BASE, f"{name.lower()}_server.log")
            log_file = open(log_path, "w", encoding="utf-8", buffering=1)
            procs[name] = subprocess.Popen(
                cmd,
                cwd=svc.get("cwd", BASE),
                stdout=log_file,
                stderr=subprocess.STDOUT,
            )
            print(f"  ✓  {name:<5}  (PID {procs[name].pid}) -> logging to {name.lower()}_server.log")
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


if __name__ == "__main__":
    start_all()
    try:
        for p in procs.values():
            p.wait()
    except KeyboardInterrupt:
        stop_all()
        sys.exit(0)
