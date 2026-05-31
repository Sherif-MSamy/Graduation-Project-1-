"""
srp_phat.py — SRP-PHAT Direction of Arrival (DOA) for a 2-microphone array.

Algorithm:
  1. Compute the cross-power spectrum of the two mic signals.
  2. Apply the PHAT (Phase Transform) weighting — normalise by magnitude
     to make it robust against coloured noise.
  3. Inverse-FFT → GCC-PHAT cross-correlation function.
  4. Peak of GCC-PHAT → Time Difference of Arrival (TDOA) in samples.
  5. TDOA → angle via:  θ = arcsin( τ·c / d )
       where τ = delay (seconds), c = speed of sound, d = mic separation.

References:
  Knapp & Carter (1976) — "The Generalised Correlation Method for
  Estimation of Time Delay"
"""

import numpy as np
import logging
from typing import Optional

from config import (
    SAMPLE_RATE, MIC_SEPARATION_M, SPEED_OF_SOUND_MS,
    MAX_DELAY_SAMPLES, FFT_SIZE, DOA_SMOOTHING
)

log = logging.getLogger(__name__)


# ── Core GCC-PHAT ───────────────────────────────────────────────────────────────

def gcc_phat(sig1: np.ndarray, sig2: np.ndarray,
             fft_size: int = FFT_SIZE,
             max_delay: int = MAX_DELAY_SAMPLES) -> tuple[np.ndarray, np.ndarray]:
    """
    Generalised Cross-Correlation with PHAT weighting.

    Parameters
    ----------
    sig1, sig2  : 1-D float arrays (same length)
    fft_size    : FFT size — should be >= 2 * len(sig1) to avoid circular alias
    max_delay   : only return lags in [-max_delay, max_delay]

    Returns
    -------
    cc      : GCC-PHAT values  (length 2*max_delay+1)
    lags    : corresponding lag values in samples
    """
    n = len(sig1)
    n_fft = max(fft_size, 2 * n)   # zero-pad to avoid circular correlation

    # FFT of both signals
    X1 = np.fft.rfft(sig1, n=n_fft)
    X2 = np.fft.rfft(sig2, n=n_fft)

    # Cross-power spectrum
    XPS = X1 * np.conj(X2)

    # PHAT weighting: divide by magnitude → unit-magnitude phasors
    magnitude = np.abs(XPS)
    magnitude = np.where(magnitude < 1e-10, 1e-10, magnitude)   # avoid ÷0
    XPS_phat  = XPS / magnitude

    # Inverse FFT → time-domain GCC
    cc_full = np.fft.irfft(XPS_phat, n=n_fft)

    # Re-arrange so lag 0 is in the centre, then crop to ±max_delay
    cc_full = np.concatenate([cc_full[-max_delay:], cc_full[:max_delay + 1]])
    lags    = np.arange(-max_delay, max_delay + 1)

    return cc_full, lags


def tdoa_from_gcc(cc: np.ndarray, lags: np.ndarray) -> int:
    """Return the lag (in samples) at the peak of the GCC-PHAT curve."""
    return int(lags[np.argmax(cc)])


def tdoa_to_angle_deg(tdoa_samples: int,
                      samplerate:   int   = SAMPLE_RATE,
                      mic_sep_m:    float = MIC_SEPARATION_M,
                      c:            float = SPEED_OF_SOUND_MS) -> Optional[float]:
    """
    Convert TDOA (samples) → angle (degrees) relative to the microphone axis.

      θ = arcsin( τ·c / d )

    Returns None if the geometry is physically impossible (|τ·c/d| > 1).
    Convention:
      0°  → sound arrives equally at both mics (directly in front / behind)
     +90° → sound comes from the right mic side
     -90° → sound comes from the left  mic side
    """
    tau_sec = tdoa_samples / samplerate          # delay in seconds
    ratio   = (tau_sec * c) / mic_sep_m          # sin(θ)

    if abs(ratio) > 1.0:
        log.debug("TDOA=%d samples → ratio=%.3f out of range", tdoa_samples, ratio)
        return None

    angle_rad = np.arcsin(np.clip(ratio, -1.0, 1.0))
    return float(np.degrees(angle_rad))


def angle_to_sector(angle_deg: Optional[float]) -> str:
    """Map continuous angle to a human-readable sector label."""
    if angle_deg is None:
        return "UNKNOWN"
    if   angle_deg < -60:  return "FAR LEFT"
    elif angle_deg < -20:  return "LEFT"
    elif angle_deg < -5:   return "SLIGHT LEFT"
    elif angle_deg <=  5:  return "FRONT / BEHIND"
    elif angle_deg <= 20:  return "SLIGHT RIGHT"
    elif angle_deg <= 60:  return "RIGHT"
    else:                  return "FAR RIGHT"


# ── SRP-PHAT Processor (stateful, with EMA smoothing) ─────────────────────────

class SRPPHATProcessor:
    """
    Wraps GCC-PHAT with exponential-moving-average smoothing of the angle
    estimate so rapid noise spikes are suppressed.

    Usage:
        proc = SRPPHATProcessor()
        angle = proc.update(left_chunk, right_chunk)
        sector = angle_to_sector(angle)
    """

    def __init__(self,
                 alpha: float = DOA_SMOOTHING,
                 fft_size: int = FFT_SIZE):
        self.alpha    = alpha          # EMA coefficient
        self.fft_size = fft_size
        self._smooth_tdoa: Optional[float] = None

    def update(self, sig_left: np.ndarray, sig_right: np.ndarray) -> Optional[float]:
        """
        Process one window of stereo audio.

        Parameters
        ----------
        sig_left, sig_right : 1-D float32 arrays (equal length)

        Returns
        -------
        Smoothed DOA angle in degrees, or None if estimation failed.
        """
        if len(sig_left) < 64 or len(sig_right) < 64:
            return None

        cc, lags = gcc_phat(sig_left, sig_right, fft_size=self.fft_size)
        raw_tdoa = tdoa_from_gcc(cc, lags)

        # EMA on TDOA (smoother than EMA on angle due to arcsin nonlinearity)
        if self._smooth_tdoa is None:
            self._smooth_tdoa = float(raw_tdoa)
        else:
            self._smooth_tdoa = (self.alpha * self._smooth_tdoa
                                 + (1.0 - self.alpha) * raw_tdoa)

        angle = tdoa_to_angle_deg(round(self._smooth_tdoa))
        log.debug("raw_tdoa=%+d  smooth=%.2f  angle=%s°",
                  raw_tdoa, self._smooth_tdoa,
                  f"{angle:.1f}" if angle is not None else "N/A")
        return angle

    def reset(self) -> None:
        self._smooth_tdoa = None

    def get_full_report(self, sig_left: np.ndarray,
                         sig_right: np.ndarray) -> dict:
        """
        Return a detailed dictionary with the full DOA analysis — useful
        for debugging or display on the glasses UI.
        """
        cc, lags = gcc_phat(sig_left, sig_right, fft_size=self.fft_size)
        raw_tdoa = tdoa_from_gcc(cc, lags)
        angle    = tdoa_to_angle_deg(raw_tdoa)
        sector   = angle_to_sector(angle)

        return {
            "raw_tdoa_samples":  raw_tdoa,
            "tdoa_microseconds": (raw_tdoa / SAMPLE_RATE) * 1e6,
            "angle_degrees":     angle,
            "sector":            sector,
            "gcc_peak_value":    float(np.max(cc)),
            "gcc_peak_confidence": float(np.max(cc) / (np.mean(np.abs(cc)) + 1e-9)),
        }


# ── Quick self-test ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)

    sr    = SAMPLE_RATE
    dur   = 0.5                     # seconds
    t     = np.linspace(0, dur, int(sr * dur), endpoint=False)
    freq  = 1000                    # 1 kHz test tone
    delay = 2                       # 2 samples → simulated source on the right

    # Synthesise a clean 1 kHz tone with a known TDOA
    sig   = np.sin(2 * np.pi * freq * t).astype(np.float32)
    left  = sig.copy()
    right = np.roll(sig, delay)     # right mic receives signal `delay` samples later

    proc   = SRPPHATProcessor()
    report = proc.get_full_report(left, right)

    print("\n── SRP-PHAT Self-Test ─────────────────────────────────────")
    for k, v in report.items():
        print(f"  {k:<30} {v}")
    print(f"\n  Expected TDOA  : {delay} samples")
    print(f"  Detected TDOA  : {report['raw_tdoa_samples']} samples")
    ok = abs(report["raw_tdoa_samples"] - delay) <= 1
    print(f"  Result         : {'✓ PASS' if ok else '✗ FAIL'}")