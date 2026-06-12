"""
Pi Camera → ASL Server bridge + MJPEG stream
==============================================
Captures frames from rpicam-vid, sends them to the ASL WebSocket server
for prediction, and serves an MJPEG HTTP stream for the mobile app.

Usage:
    python pi_cam_client.py [--server ws://localhost:8001/ws]
                            [--cam rpicam|opencv] [--interval 0.2]
                            [--mjpeg-port 5000]
"""

import asyncio
import argparse
import base64
import json
import subprocess
import time
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from socketserver import ThreadingMixIn

import cv2
import numpy as np

parser = argparse.ArgumentParser()
parser.add_argument('--server',     default='ws://localhost:8001/ws')
parser.add_argument('--cam',        choices=('rpicam', 'opencv'), default='rpicam')
parser.add_argument('--interval',   type=float, default=0.2)
parser.add_argument('--width',      type=int,   default=640)
parser.add_argument('--height',     type=int,   default=480)
parser.add_argument('--fps',        type=int,   default=30)
parser.add_argument('--mjpeg-port', type=int,   default=5000)
args = parser.parse_args()

rpicam_proc: subprocess.Popen | None = None

latest_jpeg: bytes | None = None
jpeg_lock = threading.Lock()


def cleanup():
    global rpicam_proc
    if rpicam_proc:
        rpicam_proc.kill()
        rpicam_proc.wait()


def start_rpicam():
    global rpicam_proc
    cmd = [
        'rpicam-vid',
        '-t', '0',
        '--codec', 'mjpeg',
        '--width', str(args.width),
        '--height', str(args.height),
        '--framerate', str(args.fps),
        '--inline',
        '-o', '-',
    ]
    rpicam_proc = subprocess.Popen(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=10**8,
    )
    return rpicam_proc


def rpicam_frames():
    proc = start_rpicam()
    buffer = b''
    while True:
        data = proc.stdout.read(8192)
        if not data:
            print('[rpicam] No data, restarting...')
            proc.kill()
            time.sleep(1)
            proc = start_rpicam()
            buffer = b''
            continue
        buffer += data
        a = buffer.find(b'\xff\xd8')
        b = buffer.find(b'\xff\xd9')
        if a != -1 and b != -1 and b > a:
            jpeg = buffer[a:b + 2]
            buffer = buffer[b + 2:]
            yield jpeg


def opencv_frames():
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, args.width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, args.height)
    while True:
        ret, frame = cap.read()
        if not ret:
            time.sleep(0.1)
            continue
        frame = cv2.flip(frame, 1)
        _, jpeg = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
        yield jpeg.tobytes()


# ── MJPEG HTTP Server ─────────────────────────────────────────────────────

class MJPEGHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/video_feed':
            self.send_response(200)
            self.send_header('Content-Type', 'multipart/x-mixed-replace; boundary=frame')
            self.send_header('Cache-Control', 'no-cache')
            self.send_header('Connection', 'close')
            self.end_headers()

            while True:
                with jpeg_lock:
                    jpeg = latest_jpeg
                if jpeg is None:
                    time.sleep(0.05)
                    continue
                try:
                    self.wfile.write(b'--frame\r\n')
                    self.wfile.write(b'Content-Type: image/jpeg\r\n')
                    self.wfile.write(f'Content-Length: {len(jpeg)}\r\n'.encode())
                    self.wfile.write(b'\r\n')
                    self.wfile.write(jpeg)
                    self.wfile.write(b'\r\n')
                except Exception:
                    return
                time.sleep(0.05)
        else:
            self.send_response(200)
            self.send_header('Content-Type', 'text/html')
            self.end_headers()
            self.wfile.write(b'<img src="/video_feed"/>')

    def log_message(self, format, *args):
        pass


class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    allow_reuse_address = True
    daemon_threads = True


def start_mjpeg_server():
    server = ThreadedHTTPServer(('0.0.0.0', args.mjpeg_port), MJPEGHandler)
    print(f'MJPEG stream on http://0.0.0.0:{args.mjpeg_port}/video_feed')
    server.serve_forever()


# ── Capture thread ─────────────────────────────────────────────────────────

def capture_loop():
    frame_gen = rpicam_frames() if args.cam == 'rpicam' else opencv_frames()
    for jpeg in frame_gen:
        with jpeg_lock:
            global latest_jpeg
            latest_jpeg = jpeg


# ── Async WebSocket sender ─────────────────────────────────────────────────

async def send_frames():
    from websockets.asyncio.client import connect

    while True:
        try:
            async with connect(args.server) as ws:
                print(f'Connected to ASL server at {args.server}')
                last_send = 0.0

                while True:
                    with jpeg_lock:
                        jpeg = latest_jpeg
                    if jpeg is None:
                        await asyncio.sleep(0.05)
                        continue

                    now = time.time()
                    if now - last_send < args.interval:
                        await asyncio.sleep(0.01)
                        continue
                    last_send = now

                    b64 = base64.b64encode(jpeg).decode()
                    await ws.send(json.dumps({'image': b64}))

                    try:
                        resp = await asyncio.wait_for(ws.recv(), timeout=0.05)
                        if isinstance(resp, bytes):
                            print(f'[audio] {len(resp)} bytes received')
                        else:
                            print(resp)
                    except asyncio.TimeoutError:
                        pass

        except Exception as e:
            print(f'Connection error: {e}')
            await asyncio.sleep(2)


def main():
    t_capture = threading.Thread(target=capture_loop, daemon=True)
    t_mjpeg = threading.Thread(target=start_mjpeg_server, daemon=True)
    t_capture.start()
    t_mjpeg.start()

    try:
        asyncio.run(send_frames())
    except KeyboardInterrupt:
        print('\nStopped.')
    finally:
        cleanup()


if __name__ == '__main__':
    main()
