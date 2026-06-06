"""
beamformer.py — Delay-and-Sum Beamformer
=========================================
Aligns two microphone channels using the TDOA from GCC-PHAT,
then sums them to spatially filter toward the dominant source.

Coherent (on-axis) signal: combines constructively → +6 dB
Diffuse noise:             combines incoherently  → +3 dB SNR
"""

import numpy as np
import logging
from config import SAMPLE_RATE, BEAM_GAIN, MAX_DELAY_SAMPLES, CHUNK_FRAMES

log = logging.getLogger(__name__)


class DelayAndSumBeamformer:

    def __init__(self, max_delay: int = MAX_DELAY_SAMPLES, gain: float = BEAM_GAIN,
                 history: int = 0):
        self._max_delay = max(max_delay, 4)
        self._gain      = gain
        self._tdoa      = 0.0
        # Buffer needs enough space for CHUNK_FRAMES + max_delay
        self._buf_len = history or (CHUNK_FRAMES + self._max_delay + 8)
        self._hist_l = np.zeros(self._buf_len, dtype=np.float32)
        self._hist_r = np.zeros(self._buf_len, dtype=np.float32)

    def set_tdoa(self, tdoa_samples: float) -> None:
        """
        Set the current TDOA (Time Difference of Arrival).
        Positive τ → left mic received sound first → delay left channel.
        Negative τ → right mic received sound first → delay right channel.
        """
        self._tdoa = float(np.clip(tdoa_samples, -self._max_delay, self._max_delay))

    def process(self, left: np.ndarray, right: np.ndarray) -> np.ndarray:
        """
        Delay-align both channels and sum.
        Returns mono float32 array.
        """
        n = len(left)
        # Shift old data and append new data
        self._hist_l[:-n] = self._hist_l[n:]
        self._hist_l[-n:] = left
        self._hist_r[:-n] = self._hist_r[n:]
        self._hist_r[-n:] = right

        delay  = self._tdoa

        if abs(delay) < 0.5:
            out = (self._hist_l[-n:] + self._hist_r[-n:]) * 0.5
        elif delay > 0:
            out = self._fractional_delay(self._hist_l, self._hist_r, n, delay)
        else:
            out = self._fractional_delay(self._hist_r, self._hist_l, n, -delay)

        return np.clip(out * self._gain, -1.0, 1.0).astype(np.float32)

    @staticmethod
    def _fractional_delay(early, late, n, delay):
        int_d = int(delay)
        frac  = delay - int_d
        # early is the array containing the early channel's history
        # we want to delay it by 'delay' samples.
        # late is the reference (latest channel)
        
        # early_delayed should be early channel samples from -(n + delay)
        idx_start = len(early) - n - int_d
        idx_end   = len(early) - int_d
        early_delayed = early[idx_start : idx_end]

        if len(early_delayed) < n:
            return (early[-n:] + late[-n:]) * 0.5
            
        if frac > 0:
            # Linear interpolation: (1-f)*x[t-d] + f*x[t-d-1]
            # Wait, if we want to delay more, we take samples from further back.
            # int_d is the integer delay. frac is the extra fractional delay.
            # early_delayed is x[t - int_d]
            # we need x[t - int_d - 1] for interpolation
            idx_start_next = idx_start - 1
            idx_end_next   = idx_end - 1
            if idx_start_next >= 0:
                early_next = early[idx_start_next : idx_end_next]
                early_delayed = (1 - frac) * early_delayed + frac * early_next
                
        return (early_delayed + late[-n:]) * 0.5
