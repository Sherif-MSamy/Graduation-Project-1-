"""
audio_quality_test.py — Before / After Noise Cancellation Quality Tester
=========================================================================
Two input modes:
  live  : (1) records 2 s of silence for noise floor calibration,
          then (2) records N seconds of speech
  file  : loads a pre-recorded stereo WAV (ch0 = left, ch1 = right)
          The first 2 s of the file are used for calibration — make sure
          there is no speech in that window.

Outputs:
  raw_input.wav        — original captured audio (left channel)
  processed_output.wav — after beamforming + spectral subtraction
  Metrics table printed in the terminal

Usage:
  python audio_quality_test.py --list-devices
  python audio_quality_test.py --mode live
  python audio_quality_test.py --mode live --device 1 --duration 10 --play
  python audio_quality_test.py --mode file --input recording.wav --play
"""

import argparse
import logging
import sys
import time
import wave
from pathlib import Path

import numpy as np
import sounddevice as sd

sys.path.insert(0, str(Path(__file__).parent))
from beamformer    import DelayAndSumBeamformer
from noise_reducer import WienerFilter
from srp_phat      import SRPPHATProcessor
from config        import (
    SAMPLE_RATE, CHUNK_FRAMES, DOA_WINDOW_SEC, DOA_SMOOTHING,
    SPECTRAL_FLOOR, WIENER_OVERESTIMATE, MAX_REDUCTION_DB,
    BEAMFORMER_CONFIDENCE_THRESHOLD
)

log = logging.getLogger("quality_test")

# ── ANSI colours ─────────────────────────────────────────────────────────────────
try:
    import ctypes
    ctypes.windll.kernel32.SetConsoleMode(
        ctypes.windll.kernel32.GetStdHandle(-11), 7)
except Exception:
    pass
G = "\033[92m"; Y = "\033[93m"; C = "\033[96m"; R = "\033[91m"
B = "\033[1m";  D = "\033[2m";  X = "\033[0m"

CALIB_SEC = 2.0   # seconds of silence recorded before the main recording


# ════════════════════════════════════════════════════════════════════════════════
# DEVICE HELPERS
# ════════════════════════════════════════════════════════════════════════════════

def list_devices():
    print(f"\n{B}── Audio input devices ──────────────────────────────────────{X}")
    default_idx = None
    try:
        default_idx = sd.query_devices(kind="input")["index"]
    except Exception:
        pass
    for i, dev in enumerate(sd.query_devices()):
        if dev["max_input_channels"] < 1:
            continue
        ch_tag  = f"{G}[stereo]{X}" if dev["max_input_channels"] >= 2 else f"{Y}[mono]{X}"
        def_tag = f" {C}<-- default{X}" if i == default_idx else ""
        print(f"  [{i:2d}]  {dev['name']}  {ch_tag}{def_tag}")
    print()


def get_device_info(device_index):
    if device_index is None:
        info = sd.query_devices(kind="input")
    else:
        info = sd.query_devices(device_index, "input")
    idx  = info.get("index", device_index)
    n_ch = min(int(info["max_input_channels"]), 2)
    return idx, n_ch, info["name"]


# ════════════════════════════════════════════════════════════════════════════════
# RECORDING HELPER
# ════════════════════════════════════════════════════════════════════════════════

def _record_segment(dev_idx, n_ch, samplerate, duration,
                    label, bar_color=G) -> np.ndarray:
    """
    Record `duration` seconds from the device using a callback stream.
    Shows a live level meter.
    Returns raw float32 array of shape (N, n_ch).
    """
    chunks       = []
    total_needed = int(duration * samplerate)
    frames_got   = 0
    bar_width    = 28

    def _cb(indata, frames, time_info, status):
        nonlocal frames_got
        chunks.append(indata.copy())
        frames_got += frames

    with sd.InputStream(device=dev_idx, channels=n_ch, samplerate=samplerate,
                        blocksize=1024, dtype="float32", callback=_cb):
        while frames_got < total_needed:
            time.sleep(0.05)
            if chunks:
                recent = chunks[-1][:, 0]
                rms    = float(np.sqrt(np.mean(recent ** 2)))
                db     = max(-60.0, 20.0 * np.log10(rms + 1e-9))
                filled = int((db + 60.0) / 60.0 * bar_width)
                filled = max(0, min(bar_width, filled))
                bar    = bar_color + "█" * filled + X + D + "░" * (bar_width - filled) + X
                remain = max(0.0, duration - frames_got / samplerate)
                print(f"\r  {label}  [{bar}]  {db:+5.1f} dBFS   {remain:.1f}s left  ",
                      end="", flush=True)

    print(f"\r{' ' * 72}\r", end="")   # clear the meter line

    if not chunks:
        print(f"\n  {R}ERROR: Nothing captured.{X}")
        sys.exit(1)

    raw = np.concatenate(chunks, axis=0)[:total_needed]
    return raw


# ════════════════════════════════════════════════════════════════════════════════
# LIVE RECORDING  — silence phase then speech phase
# ════════════════════════════════════════════════════════════════════════════════

def record_live(duration, device_index, samplerate):
    """
    Two-phase recording:
      Phase 1 — CALIB_SEC seconds of silence  (noise floor calibration)
      Phase 2 — `duration` seconds of speech  (the audio to test)

    Returns (calib_audio_left, left, right, n_channels).
    """
    dev_idx, n_ch, dev_name = get_device_info(device_index)

    # Fall back to mono if stereo not supported
    try:
        sd.check_input_settings(device=dev_idx, channels=n_ch,
                                samplerate=samplerate, dtype="float32")
    except sd.PortAudioError:
        if n_ch == 2:
            print(f"  {Y}Stereo not available on this device — using mono{X}")
            n_ch = 1

    print(f"\n  Device   : {dev_name}  [index {dev_idx}]")
    print(f"  Channels : {n_ch}  {'(stereo)' if n_ch >= 2 else '(mono)'}")
    print(f"  Rate     : {samplerate} Hz")
    print()

    # ── Phase 1: silence calibration ─────────────────────────────────────────
    print(f"  {B}Phase 1 — Noise calibration ({CALIB_SEC:.0f} s){X}")
    print(f"  {Y}Stay completely SILENT — do not speak{X}")
    print()
    for i in range(3, 0, -1):
        print(f"\r  Starts in {i}...  ", end="", flush=True)
        time.sleep(1)
    print(f"\r  {D}Calibrating... stay silent{X}                    ")

    calib_raw = _record_segment(dev_idx, n_ch, samplerate, CALIB_SEC,
                                label="Calibrating", bar_color=Y)
    calib_rms = float(np.sqrt(np.mean(calib_raw[:, 0] ** 2)))
    print(f"  {G}Calibration done{X}  — silence RMS: "
          f"{20*np.log10(calib_rms+1e-9):+.1f} dBFS")

    if calib_rms > 0.05:
        print(f"  {Y}Warning: silence was loud ({20*np.log10(calib_rms):+.1f} dBFS). "
              f"Try to be in a quieter environment.{X}")

    # ── Phase 2: speech recording ─────────────────────────────────────────────
    print()
    print(f"  {B}Phase 2 — Speech recording ({duration:.0f} s){X}")
    print(f"  {R}{B}Speak now!{X}")
    print()

    for i in range(3, 0, -1):
        print(f"\r  Starts in {i}...  ", end="", flush=True)
        time.sleep(1)
    print(f"\r  {R}{B}RECORDING{X}                    ")

    speech_raw = _record_segment(dev_idx, n_ch, samplerate, duration,
                                 label="Recording ", bar_color=R)
    speech_rms = float(np.sqrt(np.mean(speech_raw[:, 0] ** 2)))
    print(f"  {G}Recording done{X}  — speech RMS: "
          f"{20*np.log10(speech_rms+1e-9):+.1f} dBFS")

    if speech_rms < 1e-5:
        print(f"\n  {R}WARNING: Speech recording is nearly silent.{X}")
        print(f"  Try selecting a different device with --device N")
        ans = input("\n  Continue anyway? [y/N] ").strip().lower()
        if ans != "y":
            sys.exit(0)

    calib_left  = calib_raw[:, 0].copy()
    calib_right = calib_raw[:, 1].copy() if n_ch >= 2 else calib_raw[:, 0].copy()
    left        = speech_raw[:, 0].copy()
    right       = speech_raw[:, 1].copy() if n_ch >= 2 else speech_raw[:, 0].copy()
    return calib_left, calib_right, left, right, n_ch


# ════════════════════════════════════════════════════════════════════════════════
# FILE LOADING
# ════════════════════════════════════════════════════════════════════════════════

def load_wav(path, samplerate):
    """
    Load a WAV file.
    The first CALIB_SEC seconds are used as the calibration segment.
    Returns (calib_left, left, right, n_channels, speech_duration).
    """
    with wave.open(path, "rb") as wf:
        file_sr = wf.getframerate()
        n_ch    = wf.getnchannels()
        sw      = wf.getsampwidth()
        frames  = wf.readframes(wf.getnframes())

    dtype_map = {1: np.int8, 2: np.int16, 4: np.int32}
    raw  = np.frombuffer(frames, dtype=dtype_map.get(sw, np.int16))
    data = raw.reshape(-1, n_ch).astype(np.float32) / float(2 ** (sw * 8 - 1))

    if file_sr != samplerate:
        print(f"  {Y}Resampling {file_sr} Hz -> {samplerate} Hz ...{X}")
        from scipy.signal import resample_poly
        from math import gcd
        g    = gcd(file_sr, samplerate)
        data = resample_poly(data, samplerate // g, file_sr // g,
                             axis=0).astype(np.float32)

    calib_n     = int(CALIB_SEC * samplerate)
    calib_left  = data[:calib_n, 0].copy()
    calib_right = data[:calib_n, 1].copy() if n_ch >= 2 else data[:calib_n, 0].copy()
    speech      = data[calib_n:]

    left  = speech[:, 0].copy()
    right = speech[:, 1].copy() if n_ch >= 2 else speech[:, 0].copy()
    dur   = len(left) / samplerate

    rms = float(np.sqrt(np.mean(left ** 2)))
    if rms < 1e-5:
        print(f"  {R}WARNING: Speech portion of file appears silent{X}")
    else:
        print(f"  Signal level: {20*np.log10(rms):+.1f} dBFS  {G}OK{X}")
    print(f"  Calibration : first {CALIB_SEC:.0f} s  |  Speech : {dur:.2f} s")

    return calib_left, calib_right, left, right, n_ch, dur


# ════════════════════════════════════════════════════════════════════════════════
# DSP PIPELINE
# ════════════════════════════════════════════════════════════════════════════════

def _beamform_block(bf, use_bf, is_mono, l, r):
    """Return mono signal using the appropriate strategy."""
    if is_mono:
        return l.copy()
    if use_bf:
        return bf.process(l, r)
    return (l + r) * 0.5   # forward-facing average


def run_pipeline(calib_left, calib_right, left, right):
    """
    Full pipeline:
      1. Auto-detect beamformer from calibration audio GCC-PHAT confidence
      2. Beamform the calibration silence using the SAME method as speech
         → noise floor is calibrated at the correct signal level
      3. Calibrate Wiener filter from beamformed silence
      4. Process speech chunks: DOA → beamform → Wiener filter

    Returns (processed_mono, doa_report) — same length as left.
    """
    n_total  = len(left)
    chunk    = CHUNK_FRAMES
    is_mono  = np.allclose(left, right, atol=1e-6)

    doa_proc = SRPPHATProcessor()
    bf       = DelayAndSumBeamformer()
    nr       = WienerFilter()

    # ── Step 1: decide beamformer from calibration audio ─────────────────────
    # Run GCC-PHAT on the calibration stereo to detect stereo separation
    # before we even start processing speech.
    calib_doa = doa_proc.get_full_report(calib_left, calib_right)
    conf      = calib_doa.get("gcc_peak_confidence", 0.0)
    use_bf    = (not is_mono) and (conf >= BEAMFORMER_CONFIDENCE_THRESHOLD)
    print(f"  GCC-PHAT confidence : {conf:.2f}  →  "
          f"Beamformer: {'ON  (delay-and-sum)' if use_bf else 'OFF (direct average)'}")

    # ── Step 2: beamform calibration silence ──────────────────────────────────
    # This is the key fix: the noise floor is calibrated from the beamformed
    # signal so the gain applied by the beamformer is already baked in.
    calib_chunks = []
    for i in range(0, len(calib_left), chunk):
        cl = calib_left [i: i + chunk]
        cr = calib_right[i: i + chunk]
        if len(cl) < chunk:
            cl = np.pad(cl, (0, chunk - len(cl)))
            cr = np.pad(cr, (0, chunk - len(cr)))
        calib_chunks.append(_beamform_block(bf, use_bf, is_mono, cl, cr))
    calib_mono = np.concatenate(calib_chunks)

    # Reset beamformer history after calibration pass (fresh instance)
    bf = DelayAndSumBeamformer()

    # ── Step 3: calibrate noise floor from beamformed silence ─────────────────
    print(f"  Calibrating noise floor from "
          f"{len(calib_mono)/SAMPLE_RATE:.1f} s of beamformed silence ...")
    nr.calibrate(calib_mono)

    # ── Step 4: process speech ────────────────────────────────────────────────
    doa_buf_l, doa_buf_r = [], []
    doa_samps  = int(DOA_WINDOW_SEC * SAMPLE_RATE)
    tdoa       = 0.0
    last_doa   = {}
    out_chunks = []

    print(f"  Processing {n_total / SAMPLE_RATE:.2f} s of speech ...")

    for i in range(0, n_total, chunk):
        l = left [i: i + chunk]
        r = right[i: i + chunk]

        if len(l) < chunk:
            l = np.pad(l, (0, chunk - len(l)))
            r = np.pad(r, (0, chunk - len(r)))

        # DOA update
        doa_buf_l.append(l)
        doa_buf_r.append(r)
        if sum(len(a) for a in doa_buf_l) >= doa_samps:
            l_win    = np.concatenate(doa_buf_l)[-doa_samps:]
            r_win    = np.concatenate(doa_buf_r)[-doa_samps:]
            last_doa = doa_proc.get_full_report(l_win, r_win)
            tdoa     = (DOA_SMOOTHING * tdoa
                        + (1 - DOA_SMOOTHING) * last_doa["raw_tdoa_samples"])
            bf.set_tdoa(tdoa)
            keep      = doa_samps // 2
            doa_buf_l = [l_win[-keep:]]
            doa_buf_r = [r_win[-keep:]]

        # Beamform
        mono = _beamform_block(bf, use_bf, is_mono, l, r)

        # Wiener filter
        cleaned = nr.process(mono)
        if len(cleaned) < len(mono):
            cleaned = np.pad(cleaned, (0, len(mono) - len(cleaned)))
        elif len(cleaned) > len(mono):
            cleaned = cleaned[:len(mono)]
        out_chunks.append(cleaned)

        pct    = min(100, int((i + chunk) / n_total * 100))
        filled = pct // 5
        bar    = G + "█" * filled + X + D + "░" * (20 - filled) + X
        print(f"\r  [{bar}] {pct:3d}%", end="", flush=True)

    # Flush OLA remainder
    leftover = nr.process(np.zeros(nr.frame_n, dtype=np.float32))
    if len(leftover) > 0:
        out_chunks.append(leftover[:nr.hop_n])

    print(f"\r  {G}Processing complete{X}                              ")

    processed = (np.concatenate(out_chunks)
                 if out_chunks else np.zeros(n_total, dtype=np.float32))
    if len(processed) < n_total:
        processed = np.pad(processed, (0, n_total - len(processed)))
    else:
        processed = processed[:n_total]

    return processed.astype(np.float32), last_doa


# ════════════════════════════════════════════════════════════════════════════════
# SAVE / PLAY
# ════════════════════════════════════════════════════════════════════════════════

def save_wav(path, audio, samplerate):
    pcm16 = (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(samplerate)
        wf.writeframes(pcm16.tobytes())
    dur = len(audio) / samplerate
    rms = float(np.sqrt(np.mean(audio ** 2)))
    db  = 20.0 * np.log10(rms + 1e-9)
    print(f"  {G}Saved:{X} {path}  ({dur:.2f} s,  {db:+.1f} dBFS)")


def play_audio(audio, samplerate, label):
    dur = len(audio) / samplerate
    print(f"\n  {C}Playing: {label}  ({dur:.1f} s){X}")
    sd.play(audio.reshape(-1, 1), samplerate=samplerate, blocking=True)
    sd.wait()
    print(f"  {G}Done{X}")


# ════════════════════════════════════════════════════════════════════════════════
# METRICS
# ════════════════════════════════════════════════════════════════════════════════

def rms_db(sig):
    return float(20.0 * np.log10(np.sqrt(np.mean(sig ** 2)) + 1e-9))


def snr_estimate(sig, sr):
    fn = max(1, int(sr * 0.03))
    energies = [float(np.mean(sig[i:i+fn] ** 2))
                for i in range(0, len(sig) - fn, fn)]
    if len(energies) < 2:
        return 0.0
    energies.sort()
    n10 = max(1, len(energies) // 10)
    ne  = float(np.mean(energies[:n10]))
    se  = float(np.mean(energies[-n10:]))
    if ne < 1e-12:
        return 60.0
    return float(10.0 * np.log10(se / ne))


def spectral_flatness(sig):
    fn   = 1024
    vals = []
    for i in range(0, len(sig) - fn, fn // 2):
        frame = sig[i:i+fn] * np.hanning(fn)
        mag   = np.abs(np.fft.rfft(frame)) + 1e-12
        vals.append(float(np.exp(np.mean(np.log(mag))) / np.mean(mag)))
    return float(np.mean(vals)) if vals else 1.0


def crest_factor_db(sig):
    rms  = float(np.sqrt(np.mean(sig ** 2))) + 1e-9
    peak = float(np.max(np.abs(sig)))        + 1e-9
    return float(20.0 * np.log10(peak / rms))


def compute_metrics(sig, sr):
    return {
        "rms_db":   rms_db(sig),
        "snr_db":   snr_estimate(sig, sr),
        "flatness": spectral_flatness(sig),
        "crest_db": crest_factor_db(sig),
        "dur_s":    len(sig) / sr,
    }


def print_report(before, after, doa):
    def delta(a, b, higher_better=True):
        diff = b - a
        col  = G if (diff > 0) == higher_better else R
        return f"{col}{diff:+.2f}{X}"

    w = 48
    print()
    print(f"  {B}{'=' * w}{X}")
    print(f"  {B}  Audio Quality Report{X}")
    print(f"  {B}{'=' * w}{X}")
    print(f"  {'Metric':<24} {'Before':>8}  {'After':>8}  {'Delta':>7}")
    print(f"  {'-' * w}")
    print(f"  {'Est. SNR (dB)':<24} {before['snr_db']:>8.1f}  {after['snr_db']:>8.1f}  "
          f"{delta(before['snr_db'],  after['snr_db'],  True)}")
    print(f"  {'RMS level (dBFS)':<24} {before['rms_db']:>8.1f}  {after['rms_db']:>8.1f}  "
          f"{delta(before['rms_db'],  after['rms_db'],  False)}")
    print(f"  {'Spectral flatness':<24} {before['flatness']:>8.4f}  {after['flatness']:>8.4f}  "
          f"{delta(before['flatness'], after['flatness'], False)}")
    print(f"  {'Crest factor (dB)':<24} {before['crest_db']:>8.1f}  {after['crest_db']:>8.1f}  "
          f"{delta(before['crest_db'], after['crest_db'], True)}")
    print(f"  {'Duration (s)':<24} {before['dur_s']:>8.2f}  {after['dur_s']:>8.2f}")
    print(f"  {'-' * w}")

    if doa:
        angle   = doa.get("angle_degrees")
        sector  = doa.get("sector", "?")
        tdoa_us = doa.get("tdoa_microseconds", 0.0)
        conf    = doa.get("gcc_peak_confidence", 0.0)
        astr    = f"{angle:+.1f}" if angle is not None else "N/A"
        print(f"  {'DOA angle':<24} {astr + ' deg':>20}  {D}({sector}){X}")
        print(f"  {'TDOA':<24} {tdoa_us:>19.1f} us")
        print(f"  {'GCC-PHAT confidence':<24} {conf:>20.2f}")
        print(f"  {'-' * w}")

    snr_gain = after['snr_db']  - before['snr_db']
    flat_chg = after['flatness'] - before['flatness']
    rms_drop = after['rms_db']  - before['rms_db']
    print()

    # Flatness > 0.95 after processing = over-subtraction / silence
    if after['flatness'] > 0.95 and after['rms_db'] < -50:
        print(f"  {R}Output appears silent — noise reducer over-subtracted{X}")
        print(f"  -> Increase SPECTRAL_FLOOR in config.py  (currently {SPECTRAL_FLOOR})")
        print(f"  -> Or lower  WIENER_OVERESTIMATE in config.py  (currently {WIENER_OVERESTIMATE})")
    elif snr_gain >= 3:
        print(f"  {G}SNR improved by {snr_gain:.1f} dB — good noise reduction{X}")
    elif snr_gain >= 0:
        print(f"  {Y}SNR slightly improved (+{snr_gain:.1f} dB){X}")
        if before['snr_db'] > 20:
            print(f"  {D}(Input was already clean — light processing is correct){X}")
    else:
        print(f"  {R}SNR decreased {snr_gain:.1f} dB{X}")

    if flat_chg < -0.05:
        print(f"  {G}Spectral flatness reduced — output is more speech-like{X}")
    elif flat_chg > 0.1 and after['flatness'] < 0.95:
        print(f"  {Y}Flatness increased — try lowering WIENER_OVERESTIMATE in config.py{X}")

    if -6 < rms_drop < 0:
        print(f"  {G}RMS dropped {abs(rms_drop):.1f} dB — expected light attenuation{X}")
    elif rms_drop < -12:
        print(f"  {Y}RMS dropped {abs(rms_drop):.1f} dB — increase SPECTRAL_FLOOR "
              f"if speech sounds thin{X}")

    print(f"  {B}{'=' * w}{X}")
    print()


# ════════════════════════════════════════════════════════════════════════════════
# MAIN
# ════════════════════════════════════════════════════════════════════════════════

def run(args):
    print(f"\n{B}{'=' * 52}{X}")
    print(f"{B}  Audio Quality Tester — Noise Cancellation{X}")
    print(f"{B}{'=' * 52}{X}")
    print(f"\n  {D}How it works:{X}")
    print(f"  {D}  Phase 1 — {CALIB_SEC:.0f}s SILENCE  : stay quiet, captures noise floor{X}")
    print(f"  {D}  Phase 2 — {args.duration:.0f}s SPEECH   : speak normally{X}")
    print(f"  {D}  Result  — before/after WAV files + metrics table{X}")

    # ── Step 1: acquire audio ─────────────────────────────────────────────────
    print(f"\n{B}[ 1 / 3 ]  Acquire audio{X}")
    if args.mode == "live":
        calib_left, calib_right, left, right, n_ch = record_live(
            duration     = args.duration,
            device_index = args.device,
            samplerate   = SAMPLE_RATE,
        )
    else:
        if not args.input:
            print(f"{R}--input <file.wav> is required in file mode{X}", file=sys.stderr)
            sys.exit(1)
        calib_left, calib_right, left, right, n_ch, dur = load_wav(args.input, SAMPLE_RATE)
        print(f"  File   : {args.input}  |  Speech: {dur:.2f} s  |  Channels: {n_ch}")

    # Save raw speech immediately
    raw_path = args.out_raw or "raw_input.wav"
    save_wav(raw_path, left, SAMPLE_RATE)

    # ── Step 2: process ───────────────────────────────────────────────────────
    print(f"\n{B}[ 2 / 3 ]  Process{X}")
    processed, doa_info = run_pipeline(calib_left, calib_right, left, right)

    proc_path = args.out_proc or "processed_output.wav"
    save_wav(proc_path, processed, SAMPLE_RATE)

    # ── Step 3: metrics ───────────────────────────────────────────────────────
    print(f"\n{B}[ 3 / 3 ]  Metrics{X}")
    m_before = compute_metrics(left,      SAMPLE_RATE)
    m_after  = compute_metrics(processed, SAMPLE_RATE)
    print_report(m_before, m_after, doa_info)

    # ── Optional playback ─────────────────────────────────────────────────────
    if args.play:
        input(f"  Press Enter to play {B}BEFORE{X} (raw)...")
        play_audio(left,      SAMPLE_RATE, "BEFORE -- raw input")
        input(f"  Press Enter to play {B}AFTER{X}  (processed)...")
        play_audio(processed, SAMPLE_RATE, "AFTER  -- processed")
    print()


# ════════════════════════════════════════════════════════════════════════════════
# CLI
# ════════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING,
                        format="%(asctime)s [%(levelname)s] %(message)s")

    p = argparse.ArgumentParser(
        description="Before/after noise cancellation audio quality tester",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python audio_quality_test.py --list-devices
  python audio_quality_test.py --mode live
  python audio_quality_test.py --mode live --device 1 --duration 10 --play
  python audio_quality_test.py --mode file --input recording.wav --play

NOTE for --mode file:
  The first 2 seconds of the file are used as the noise calibration window.
  Make sure there is no speech in those first 2 seconds.
        """
    )
    p.add_argument("--mode",         choices=["live", "file"], default="live")
    p.add_argument("--input",  "-i", type=str,   default=None)
    p.add_argument("--duration","-d",type=float, default=10.0,
                   help="Speech recording seconds (live mode, default 10)")
    p.add_argument("--device",       type=int,   default=None,
                   help="Input device index (see --list-devices)")
    p.add_argument("--play",         action="store_true",
                   help="Play back raw and processed audio after analysis")
    p.add_argument("--out-raw",      type=str,   default=None)
    p.add_argument("--out-proc",     type=str,   default=None)
    p.add_argument("--list-devices", action="store_true")

    args = p.parse_args()
    if args.list_devices:
        list_devices()
    else:
        run(args)