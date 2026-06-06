"""
audio_capture.py — Dual INMP441 I2S Stereo Capture (v5: native ALSA arecord)
==========================================================================
Captures 24-bit stereo audio from two INMP441 microphones over I2S and
returns normalised float32 arrays in [-1.0, +1.0] at SAMPLE_RATE.

Why native ALSA arecord
-----------------------
The async callback model and synchronous `sd.RawInputStream` both rely on
PortAudio, which often struggles to negotiate exact block sizes with the
I2S driver on the Pi Zero 2 W, resulting in tiny reads and pipeline starvation
(~372 samp/s instead of 16,000 samp/s).

This version completely bypasses PortAudio for the capture stream. It spawns 
a lightweight native ALSA `arecord` subprocess and reads the raw binary 
S32_LE stream directly from stdout. This guarantees we get exactly the 
number of bytes we ask for, keeping the pipeline at full speed.

INMP441 I2S format:
  - 32-bit I2S frames, audio in upper 24 bits (bits 31:8), lower 8 bits = 0
  - Left  mic: L/R pin → GND   → I2S channel 0 (WS = LOW)
  - Right mic: L/R pin → 3.3V  → I2S channel 1 (WS = HIGH)
"""

import logging
import numpy as np
import sounddevice as sd
import subprocess

from config import (
    SAMPLE_RATE, CHANNELS, CAPTURE_DTYPE,
    INMP441_BIT_SHIFT, CHUNK_FRAMES,
    CAPTURE_DEVICE, CAPTURE_RATE, DECIM_FACTOR, CAPTURE_BLOCKSIZE,
)

log = logging.getLogger(__name__)

_VERSION_BANNER = ">>> audio_capture v5 — native ALSA arecord subprocess <<<"

_INT24_MAX = float(2 ** 23)


def inmp441_to_float32(raw: np.ndarray) -> np.ndarray:
    """
    Convert raw int32 INMP441 samples → normalised float32 [-1, 1].
    The INMP441 packs 24-bit audio into the upper 24 bits of a 32-bit frame.
    """
    return (raw >> INMP441_BIT_SHIFT).astype(np.int32).astype(np.float32) / _INT24_MAX


class DualMicCapture:
    """
    Synchronous stereo I2S capture from two INMP441 microphones.
    Captures at CAPTURE_RATE (48 kHz) and decimates to SAMPLE_RATE (16 kHz).

    Usage:
        cap = DualMicCapture()
        cap.start()
        left, right = cap.read_chunk()   # float32 arrays @ SAMPLE_RATE, len=out_chunk
        cap.stop()
    """

    def __init__(self, device=CAPTURE_DEVICE, capture_rate=CAPTURE_RATE,
                 out_chunk=CHUNK_FRAMES, decim=DECIM_FACTOR,
                 blocksize=CAPTURE_BLOCKSIZE):
        self.device       = device
        self.capture_rate = capture_rate
        self.out_rate     = SAMPLE_RATE
        self.out_chunk    = out_chunk
        self.decim        = max(1, int(decim))
        self.blocksize    = blocksize
        self.cap_chunk    = out_chunk * self.decim   # raw frames per output chunk
        self._stream_proc = None
        self._running     = False
        self._call_count  = 0   # for periodic sample-count diagnostic

    # def start(self):
    #     log.info(_VERSION_BANNER)
    #     log.info("Opening I2S native ALSA arecord device=%r %d Hz, cap_chunk=%d frames, "
    #              "decim=%d → %d Hz, out_chunk=%d samples",
    #              self.device, self.capture_rate, self.cap_chunk, 
    #              self.decim, self.out_rate, self.out_chunk)

    #     # Bypass PortAudio and use native ALSA arecord
    #     cmd = [
    #         "arecord", "-D", f"hw:{self.device}", "-c", str(CHANNELS),
    #         "-r", str(self.capture_rate), "-f", "S32_LE", "-t", "raw", "-q"
    #     ]
        
    #     # Buffer size: cap_chunk * 8 bytes (2 channels * 4 bytes per 32-bit sample)
    #     self._stream_proc = subprocess.Popen(
    #         cmd, stdout=subprocess.PIPE, bufsize=self.cap_chunk * 8
    #     )
    #     self._running    = True
    #     self._call_count = 0
    #     log.info("I2S stream running via native arecord — Left=ch0 (L/R→GND)  Right=ch1 (L/R→3.3V)")

    def start(self):
        log.info(_VERSION_BANNER)
        log.info("Opening I2S native ALSA arecord device=%r %d Hz, cap_chunk=%d frames, "
                 "decim=%d → %d Hz, out_chunk=%d samples",
                 self.device, self.capture_rate, self.cap_chunk, 
                 self.decim, self.out_rate, self.out_chunk)

        # Bypass PortAudio and explicitly lock ALSA period sizes to prevent 
        # interrupt storms when Bluetooth is active.
        cmd = [
            "arecord", "-D", f"hw:{self.device}", "-c", str(CHANNELS),
            "-r", str(self.capture_rate), "-f", "S32_LE", "-t", "raw",
            "--period-size", str(self.blocksize),
            "--buffer-size", str(self.blocksize * 32),
            "-q"
        ]
        
        # Buffer size: cap_chunk * 8 bytes (2 channels * 4 bytes per 32-bit sample)
        self._stream_proc = subprocess.Popen(
            cmd, stdout=subprocess.PIPE, bufsize=self.cap_chunk * 8
        )
        self._running    = True
        self._call_count = 0
        log.info("I2S stream running via native arecord — Left=ch0 (L/R→GND)  Right=ch1 (L/R→3.3V)")

    def stop(self):
        if hasattr(self, '_stream_proc') and self._stream_proc:
            try:
                self._stream_proc.terminate()
                self._stream_proc.wait(timeout=1.0)
            except Exception:
                try:
                    self._stream_proc.kill()
                except Exception:
                    pass
            self._stream_proc = None
            
        self._running = False
        log.info("I2S stream stopped.")

    def _decimate(self, x: np.ndarray) -> np.ndarray:
        """Average non-overlapping groups of DECIM_FACTOR (box anti-alias + ↓)."""
        if self.decim <= 1:
            return x.astype(np.float32)
        n = (len(x) // self.decim) * self.decim
        if n == 0:
            return np.zeros(0, dtype=np.float32)
        return x[:n].reshape(-1, self.decim).mean(axis=1).astype(np.float32)

    def read_chunk(self, timeout=1.0):
        """
        Returns (left, right) float32 arrays of length out_chunk at SAMPLE_RATE.

        Synchronous: reads exactly cap_chunk frames from the arecord stdout,
        then decimates to out_chunk output samples. Length is deterministic.
        """
        if not self._running or not self._stream_proc:
            s = np.zeros(self.out_chunk, dtype=np.float32)
            return s, s

        try:
            # Expected bytes: 8 bytes per frame (2 channels * 4 bytes/int32)
            expected_bytes = self.cap_chunk * 8
            raw_bytes = self._stream_proc.stdout.read(expected_bytes)
            
            if not raw_bytes or len(raw_bytes) < expected_bytes:
                log.warning("arecord read underflow — returning silence")
                s = np.zeros(self.out_chunk, dtype=np.float32)
                return s, s

            # data is a binary buffer of cap_chunk * CHANNELS int32 samples.
            arr = np.frombuffer(raw_bytes, dtype=np.int32).reshape(-1, CHANNELS)

            left  = self._decimate(inmp441_to_float32(arr[:, 0]))
            right = self._decimate(inmp441_to_float32(arr[:, 1]))

            # Decimation should produce exactly out_chunk samples; sanity-pad/trim.
            if len(left) != self.out_chunk:
                log.warning("decimate produced %d, expected %d — fixing", len(left), self.out_chunk)
                if len(left) > self.out_chunk:
                    left, right = left[: self.out_chunk], right[: self.out_chunk]
                else:
                    pad = self.out_chunk - len(left)
                    left  = np.concatenate([left,  np.zeros(pad, dtype=np.float32)])
                    right = np.concatenate([right, np.zeros(pad, dtype=np.float32)])

            # Periodic diagnostic so we can SEE that chunks are arriving.
            self._call_count += 1
            if self._call_count % 32 == 1:   # ~once per second at 32 iters/s
                log.info("[CAP] read_chunk #%d: raw_frames=%d → out_samples=%d L_rms=%.4f R_rms=%.4f",
                         self._call_count, arr.shape[0], len(left),
                         float(np.sqrt(np.mean(left * left))),
                         float(np.sqrt(np.mean(right * right))))

            return left, right
            
        except Exception as e:
            log.error("Error reading from arecord: %s", e)
            s = np.zeros(self.out_chunk, dtype=np.float32)
            return s, s

    def read_seconds(self, duration_sec: float):
        """Record duration_sec of audio and return (left, right) at SAMPLE_RATE."""
        n = max(1, int(np.ceil(duration_sec * self.out_rate / self.out_chunk)))
        ls, rs = [], []
        for _ in range(n):
            l, r = self.read_chunk()
            ls.append(l); rs.append(r)
        return np.concatenate(ls), np.concatenate(rs)

    @property
    def is_running(self):
        return self._running


if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)
    print("\nAvailable audio devices:")
    try:
        for i, dev in enumerate(sd.query_devices()):
            if dev["max_input_channels"] >= 2:
                print(f"  [{i:2d}] {dev['name']}  ch={dev['max_input_channels']}")
    except Exception as e:
        print(f"Could not query devices via sounddevice: {e}")

    cap = DualMicCapture()
    cap.start()
    print("Recording 3 s — speak near the microphones ...")
    left, right = cap.read_seconds(3.0)
    cap.stop()
    rms_l = float(np.sqrt(np.mean(left  ** 2)))
    rms_r = float(np.sqrt(np.mean(right ** 2)))
    print(f"Samples captured: L={len(left)} R={len(right)} (expect ~{int(3*SAMPLE_RATE)})")
    print(f"Left  mic RMS = {rms_l:.5f}  {'OK' if rms_l > 1e-4 else 'SILENT — check wiring'}")
    print(f"Right mic RMS = {rms_r:.5f}  {'OK' if rms_r > 1e-4 else 'SILENT — check wiring'}")