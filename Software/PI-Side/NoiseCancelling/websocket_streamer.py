"""
websocket_streamer.py — WebSocket Audio Stream Server
======================================================
Streams processed mono PCM16 audio to the Deaf-Mute-Assistance-Device
phone app over WebSocket (raw binary frames).  Replaces the legacy
Bluetooth RFCOMM streamer — WiFi is faster, no base64 overhead, no
pairing required.

Wire framing
------------
Each message is a binary WebSocket frame containing raw PCM16 LE mono
audio bytes (Int16Array on the JS side).  WebSocket handles all framing
and binary safety — no base64 needed.

Usage:
    srv = WebSocketStreamServer()
    info = srv.start()   # returns a human-readable status string
    srv.push(audio)      # float32 numpy array in [-1, 1]
    srv.stop()
"""

import asyncio
import logging
import threading
import numpy as np
import websockets

from config import WS_HOST, WS_PORT

log = logging.getLogger(__name__)


def _float32_to_pcm16(audio: np.ndarray) -> bytes:
    return (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16).tobytes()


class WebSocketStreamServer:
    """
    WebSocket server — streams processed mono PCM16 audio as raw binary
    frames.  Runs in a background thread with its own asyncio event loop.

    Listens on WS_HOST:WS_PORT and accepts multiple phone connections.
    push() discards the oldest chunk rather than blocking if the send
    queue is full.

    API matches the legacy BluetoothStreamServer for drop-in replacement.
    """

    def __init__(self, host=WS_HOST, port=WS_PORT):
        self.host = host
        self.port = port
        self._clients: set[websockets.WebSocketServerProtocol] = set()
        # Queue is created on the event-loop thread so it binds to the right loop
        self._send_queue: asyncio.Queue[bytes] | None = None
        self._running = False
        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._server: websockets.WebSocketServer | None = None
        # Signalled when the event loop is ready to accept push() calls
        self._ready = threading.Event()

        # --- DIAGNOSTIC: throughput counters ---
        self._diag_pushed = 0
        self._diag_sent = 0
        self._diag_dropped = 0
        self._diag_last: float | None = None

    # ── Public API ────────────────────────────────────────────────────

    def start(self) -> str:
        """Start the WebSocket server thread and return a status string."""
        self._running = True
        self._thread = threading.Thread(
            target=self._run_event_loop, daemon=True, name="ws-server"
        )
        self._thread.start()
        # Wait up to 5 s for the event loop to be ready
        self._ready.wait(timeout=5.0)
        return (f"WebSocket  ws://{self.host}:{self.port}  "
                f"(raw PCM16 binary frames)")

    def stop(self):
        """Shut down the server and event loop."""
        self._running = False
        # The broadcast loop will exit on self._running = False.
        # We join the thread to wait for it to finish.
        if self._thread is not None:
            self._thread.join(timeout=3.0)

    def push(self, audio: np.ndarray):
        """
        Push a float32 chunk to the WS stream.
        If no phone is connected the PCM bytes are silently discarded.
        If the queue is full the oldest chunk is dropped to prevent lag.
        Thread-safe: schedules the put on the event loop via call_soon_threadsafe.
        """
        self._diag_pushed += len(audio)
        pcm = _float32_to_pcm16(audio)
        if self._loop is not None and self._loop.is_running() and self._running:
            self._loop.call_soon_threadsafe(self._async_put, pcm)

    def _async_put(self, pcm: bytes):
        """Called on the event loop thread — never blocks."""
        if not self._running:
            return
        q = self._send_queue
        if q is None:
            return
        try:
            q.put_nowait(pcm)
        except asyncio.QueueFull:
            self._diag_dropped += 1
            try:
                q.get_nowait()
            except asyncio.QueueEmpty:
                pass
            try:
                q.put_nowait(pcm)
            except asyncio.QueueFull:
                pass

    # ── Internal event-loop runner ────────────────────────────────────

    def _run_event_loop(self):
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        # Create the queue on THIS loop so bindings are correct
        self._send_queue = asyncio.Queue(maxsize=128)
        self._ready.set()
        try:
            self._loop.run_until_complete(self._serve())
        finally:
            self._loop.close()

    async def _serve(self):
        self._server = await websockets.serve(
            self._handler,
            self.host,
            self.port,
            max_size=None,
            ping_interval=20,
            ping_timeout=10,
        )
        log.info("WebSocket server listening on ws://%s:%d", self.host, self.port)
        print(f"\n  WebSocket server: ws://{self.host}:{self.port}")
        try:
            await self._broadcast_loop()
        finally:
            self._server.close()
            await self._server.wait_closed()

    async def _handler(self, websocket: websockets.WebSocketServerProtocol):
        """Handle one phone connection — keep it open until disconnect."""
        self._clients.add(websocket)
        remote = websocket.remote_address
        log.info("Phone connected via WebSocket: %s", remote)
        print(f"\n  +  Phone connected via WebSocket: {remote}")
        try:
            async for _ in websocket:
                pass
        except websockets.ConnectionClosed:
            pass
        finally:
            self._clients.discard(websocket)
            if self._clients:
                log.info("Phone disconnected (%s) — %d client(s) remain",
                         remote, len(self._clients))
                print(f"  x  Phone disconnected ({remote}) — "
                      f"{len(self._clients)} client(s) remain")
            else:
                log.info("Phone disconnected (%s) — no clients", remote)
                print(f"  x  Phone disconnected ({remote}) — waiting ...")

    async def _broadcast_loop(self):
        """Dequeue PCM bytes and broadcast to all connected clients."""
        while self._running:
            try:
                pcm = await asyncio.wait_for(self._send_queue.get(), timeout=0.1)
            except asyncio.TimeoutError:
                pcm = None

            if pcm is not None and self._clients:
                try:
                    websockets.broadcast(self._clients, pcm)
                    self._diag_sent += len(pcm) // 2
                except Exception as e:
                    log.warning("Broadcast error: %s", e)

            # --- DIAGNOSTIC: log produced-vs-sent throughput once/sec ---
            if self._loop is not None:
                now = self._loop.time()
                if self._diag_last is None:
                    self._diag_last = now
                elif now - self._diag_last >= 1.0:
                    log.info("[RATE] produced=%d samp/s  sent=%d samp/s  "
                             "dropped=%d frames/s  clients=%d  queue=%d/128",
                             self._diag_pushed, self._diag_sent,
                             self._diag_dropped, len(self._clients),
                             self._send_queue.qsize())
                    self._diag_pushed = 0
                    self._diag_sent = 0
                    self._diag_dropped = 0
                    self._diag_last = now
