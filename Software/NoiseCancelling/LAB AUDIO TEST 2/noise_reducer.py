"""
noise_reducer.py — Wiener Filter Noise Reducer
===============================================

Replaces the spectral subtraction approach with a per-bin Wiener filter.

Why Wiener filter instead of spectral subtraction:
  Spectral subtraction computes:  clean = signal - alpha * noise
  This can go to zero (or negative) when signal ≈ alpha * noise, which is
  exactly what happens in quiet environments where speech and noise are close
  in level.

  The Wiener filter instead computes a multiplicative gain per bin:
    G[k] = SNR[k] / (SNR[k] + 1)
  where SNR[k] = power[k] / noise_floor[k]

  This naturally scales:
    SNR >> 1  (speech formant, 20+ dB above noise)  →  G ≈ 1.0  (leave alone)
    SNR =  4  (signal 6 dB above noise)             →  G = 0.80
    SNR =  1  (signal equals noise)                 →  G = 0.50
    SNR = 0.1 (signal below noise floor)            →  G = 0.09

  Critically, G is always > 0 — the filter NEVER subtracts to zero.
  A MAX_REDUCTION_DB cap provides an additional hard floor.

  The noise floor update is gated: it only runs when the current frame
  is identified as a noise-only frame (overall power close to noise level).
  This prevents speech from contaminating the noise estimate.
"""

import numpy as np
import logging
from config import (
    SAMPLE_RATE, NOISE_REDUCE_ENABLED, NOISE_FLOOR_DECAY,
    WIENER_OVERESTIMATE, MAX_REDUCTION_DB, SPECTRAL_FLOOR
)

log = logging.getLogger(__name__)


class WienerFilter:

    # A frame is considered "speech" when its total power is more than
    # this factor above the noise floor. During speech frames the noise
    # floor estimate is frozen.
    SPEECH_FRAME_THRESHOLD = 6.0   # 6× power = ~8 dB above noise

    def __init__(self,
                 samplerate    = SAMPLE_RATE,
                 frame_ms      = 32,
                 overlap       = 0.5,
                 overestimate  = WIENER_OVERESTIMATE,
                 max_atten_db  = MAX_REDUCTION_DB,
                 floor         = SPECTRAL_FLOOR,
                 decay         = NOISE_FLOOR_DECAY):

        self.sr           = samplerate
        self.overestimate = overestimate
        self.floor        = floor          # minimum gain (fraction, 0–1)
        self.max_gain_min = 10 ** (-max_atten_db / 20.0)   # amplitude minimum
        self.decay        = decay
        self.enabled      = NOISE_REDUCE_ENABLED

        self.frame_n = int(samplerate * frame_ms / 1000)
        self.hop_n   = int(self.frame_n * (1 - overlap))
        self.win     = np.hanning(self.frame_n).astype(np.float32)
        self.n_bins  = self.frame_n // 2 + 1

        # Noise floor: initialised tiny, will be set properly by calibrate()
        self._noise_floor = np.ones(self.n_bins, dtype=np.float64) * 1e-12
        self._calibrated  = False

        # OLA buffers
        self._ola_buf = np.zeros(self.frame_n, dtype=np.float32)
        self._in_buf  = np.zeros(0, dtype=np.float32)

    # ── Noise floor calibration ──────────────────────────────────────────────

    def calibrate(self, silence_audio: np.ndarray) -> None:
        """
        Estimate the noise floor from a silence segment.
        Uses the median power across all frames — robust to occasional
        transients or a brief word that sneaks into the silence window.
        """
        n_frames = (len(silence_audio) - self.frame_n) // self.hop_n
        if n_frames < 2:
            log.warning("Calibration segment too short (%d frames)", n_frames)
            return

        powers = []
        for i in range(n_frames):
            frame = silence_audio[i * self.hop_n: i * self.hop_n + self.frame_n]
            mag   = np.abs(np.fft.rfft(frame * self.win).astype(np.complex128))
            powers.append(mag ** 2)

        stacked           = np.stack(powers, axis=0)    # (n_frames, n_bins)
        self._noise_floor = np.median(stacked, axis=0)  # robust estimator
        self._calibrated  = True

        rms    = float(np.sqrt(np.mean(silence_audio ** 2)))
        rms_db = 20.0 * np.log10(rms + 1e-9)
        print(f"    Silence RMS   : {rms_db:+.1f} dBFS")

        if rms_db < -50:
            print(f"    Environment   : Very quiet — noise reduction will be gentle")
        elif rms_db < -40:
            print(f"    Environment   : Quiet room — noise reduction moderate")
        elif rms_db < -30:
            print(f"    Environment   : Moderate background noise")
        else:
            print(f"    Environment   : Loud background — strong reduction applied")

    # ── Per-frame processing ─────────────────────────────────────────────────

    def _process_frame(self, frame: np.ndarray) -> np.ndarray:
        windowed  = frame * self.win
        spectrum  = np.fft.rfft(windowed)
        magnitude = np.abs(spectrum).astype(np.float64)
        phase     = np.angle(spectrum)
        power     = magnitude ** 2

        # ── Noise floor update (only during quiet/noise frames) ───────────────
        total_power = float(np.mean(power))
        total_noise = float(np.mean(self._noise_floor)) + 1e-12
        frame_snr   = total_power / total_noise

        is_noise_frame = (frame_snr < self.SPEECH_FRAME_THRESHOLD)
        if is_noise_frame:
            # Rolling average update — tracks slow changes in background noise
            self._noise_floor = (self.decay * self._noise_floor
                                 + (1.0 - self.decay) * power)

        # ── Wiener gain ───────────────────────────────────────────────────────
        # Over-estimate noise floor slightly to be conservative
        eff_noise = self._noise_floor * self.overestimate

        # Per-bin a-priori SNR estimate
        bin_snr = power / (eff_noise + 1e-12)

        # Wiener gain: G = SNR / (SNR + 1)  ∈ (0, 1)
        gain = bin_snr / (bin_snr + 1.0)

        # Apply hard minimum gain (prevents silence in any bin)
        gain = np.maximum(gain, self.floor)
        gain = np.maximum(gain, self.max_gain_min)

        # Apply gain to magnitude
        clean_mag  = (magnitude * gain).astype(np.float32)
        clean_spec = clean_mag * np.exp(1j * phase)
        return np.fft.irfft(clean_spec).real.astype(np.float32)

    # ── Streaming interface ──────────────────────────────────────────────────

    def process(self, audio: np.ndarray) -> np.ndarray:
        """
        Process a float32 audio chunk of any length.
        Returns a float32 array of processed samples (may be shorter due to OLA).
        """
        if not self.enabled:
            return audio

        self._in_buf = np.concatenate([self._in_buf, audio])
        out_samples  = []

        while len(self._in_buf) >= self.frame_n:
            frame        = self._in_buf[:self.frame_n]
            self._in_buf = self._in_buf[self.hop_n:]
            cleaned      = self._process_frame(frame)

            overlap_len = self.frame_n - self.hop_n
            self._ola_buf[:overlap_len] += cleaned[:overlap_len]
            out_samples.append(self._ola_buf[:self.hop_n].copy())
            self._ola_buf[:overlap_len] = cleaned[self.hop_n:]
            self._ola_buf[overlap_len:] = 0.0

        if out_samples:
            return np.concatenate(out_samples).astype(np.float32)
        return np.zeros(0, dtype=np.float32)