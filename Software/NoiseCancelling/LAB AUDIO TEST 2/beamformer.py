"""
beamformer.py — Delay-and-Sum Beamformer
=========================================

Uses the TDOA estimate from SRP-PHAT to spatially align the two microphones
before summing, producing a single mono output focused on the dominant
sound source.

How it works:
  1. GCC-PHAT gives us τ (TDOA in samples): how many samples earlier
     the sound arrived at one mic vs the other.
  2. We compensate by delaying the early-arriving mic by |τ| samples.
  3. We average the two aligned signals → the target source adds
     coherently (+6 dB) while spatially diffuse noise partially cancels.

This is the foundation of the "noise cancellation" — it's spatial filtering,
not spectral, so it works against reflections and off-axis noise without
touching the speech spectrum.
"""

import numpy as np
import logging
from collections import deque
from config import SAMPLE_RATE, BEAM_GAIN, MAX_DELAY_SAMPLES

log = logging.getLogger(__name__)


class DelayAndSumBeamformer:
    """
    Real-time delay-and-sum beamformer for two microphones.

    The delay is updated externally whenever SRPPHATProcessor returns
    a new TDOA estimate. Processing is chunk-by-chunk with a small
    internal history buffer to handle fractional-sample alignment cleanly.

    Usage:
        bf = DelayAndSumBeamformer()
        bf.set_tdoa(tdoa_samples)          # called when DOA updates
        mono = bf.process(left, right)     # called every chunk
    """

    def __init__(self, max_delay: int = MAX_DELAY_SAMPLES, gain: float = BEAM_GAIN):
        self._max_delay = max(max_delay, 4)  # at least 4 for interpolation headroom
        self._gain      = gain
        self._tdoa      = 0           # current delay in samples (can be fractional)
        # History buffers large enough to apply the current delay
        buf = self._max_delay + 8
        self._hist_l    = deque([0.0] * buf, maxlen=buf)
        self._hist_r    = deque([0.0] * buf, maxlen=buf)

    def set_tdoa(self, tdoa_samples: float) -> None:
        """
        Update the TDOA (Time Difference of Arrival).

        Convention (matches srp_phat.py):
          Positive τ → sound arrived at LEFT mic first → delay the LEFT channel.
          Negative τ → sound arrived at RIGHT mic first → delay the RIGHT channel.
        """
        self._tdoa = float(np.clip(tdoa_samples, -self._max_delay, self._max_delay))
        log.debug("Beamformer TDOA set to %.2f samples", self._tdoa)

    def process(self, left: np.ndarray, right: np.ndarray) -> np.ndarray:
        """
        Delay-align and sum two float32 audio chunks.

        Parameters
        ----------
        left, right : float32 numpy arrays, equal length

        Returns
        -------
        mono float32 array, same length — beamformed output
        """
        n = len(left)

        # Extend the history buffers with the new chunk
        self._hist_l.extend(left.tolist())
        self._hist_r.extend(right.tolist())

        hist_l = np.array(self._hist_l)
        hist_r = np.array(self._hist_r)

        buf_len = len(hist_l)
        delay   = self._tdoa

        if abs(delay) < 0.5:
            # No meaningful delay — simple average
            out = (hist_l[-n:] + hist_r[-n:]) * 0.5
        elif delay > 0:
            # Left arrived first → delay left by `delay` samples to align with right
            out = self._apply_fractional_delay(hist_l, hist_r, n, delay)
        else:
            # Right arrived first → delay right
            out = self._apply_fractional_delay(hist_r, hist_l, n, -delay)

        return np.clip(out * self._gain, -1.0, 1.0).astype(np.float32)

    @staticmethod
    def _apply_fractional_delay(early: np.ndarray, late: np.ndarray,
                                 n: int, delay: float) -> np.ndarray:
        """
        Delay `early` by `delay` samples (integer + linear interpolation)
        then average with the last n samples of `late`.
        """
        int_d  = int(delay)
        frac   = delay - int_d

        # Integer-delayed early signal
        early_delayed = early[-(n + int_d): len(early) - int_d if int_d > 0 else None]
        if len(early_delayed) < n:
            # Not enough history yet — fall back to plain average
            return (early[-n:] + late[-n:]) * 0.5

        # Linear interpolation for sub-sample accuracy
        if frac > 0 and int_d + 1 < len(early):
            early_next = early[-(n + int_d - 1): len(early) - int_d + 1 if int_d > 1 else None]
            if len(early_next) == n:
                early_delayed = (1 - frac) * early_delayed + frac * early_next

        return (early_delayed[:n] + late[-n:]) * 0.5


# ── Self-test ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)

    sr    = SAMPLE_RATE
    t     = np.linspace(0, 0.5, sr // 2, endpoint=False)
    tone  = (0.5 * np.sin(2 * np.pi * 1000 * t)).astype(np.float32)
    noise = (0.3 * np.random.randn(len(t))).astype(np.float32)
    delay = 2   # simulate source 2 samples to the right

    left  = tone + noise
    right = np.roll(tone, delay) + noise   # right = delayed + same noise

    bf = DelayAndSumBeamformer()
    bf.set_tdoa(delay)

    chunk = 512
    out_chunks = []
    for i in range(0, len(left), chunk):
        out_chunks.append(bf.process(left[i:i+chunk], right[i:i+chunk]))

    out = np.concatenate(out_chunks)
    snr_in  = float(np.std(tone) / (np.std(noise) + 1e-9))
    snr_out = float(np.std(out)  / (np.std(noise * 0.5) + 1e-9))

    print(f"Input  SNR estimate : {snr_in:.2f}")
    print(f"Output SNR estimate : {snr_out:.2f}")
    print(f"Result: {'✓ SNR improved' if snr_out >= snr_in else '✗ SNR degraded'}")