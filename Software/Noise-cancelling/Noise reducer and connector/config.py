# config.py — Smart Glasses RPi Zero 2W Configuration
# =====================================================
# Values marked "<-- CHANGE IF NEEDED" are the ones you may need to adjust.

# ── Audio Capture ────────────────────────────────────────────────────────────────
SAMPLE_RATE         = 16000       # Hz — pipeline / output rate (after decimation)
CHANNELS            = 2           # stereo: Left mic = ch0, Right mic = ch1
CAPTURE_DTYPE       = "int32"     # INMP441: 24-bit audio in 32-bit I2S frames
INMP441_BIT_SHIFT   = 8           # right-shift to recover 24-bit value
CHUNK_FRAMES        = 512         # OUTPUT samples per processing block (~32 ms @ 16 kHz)

# Capture device + rate.
# The Google voiceHAT / INMP441 I2S card runs natively at 48 kHz only.  Asking
# ALSA's "sysdefault" to resample 48k→16k proved UNSTABLE on this Pi — it would
# intermittently collapse to ~1/30th of real time, starving the pipeline.  So
# we open the RAW hw card at 48 kHz and decimate to 16 kHz in software
# (averaging DECIM_FACTOR samples = a cheap anti-alias box filter).
#
# CAPTURE_DEVICE: PortAudio device index OR name substring.  Use the INTEGER
# index that `python3 audio_capture.py` shows for the I2S hw card.
CAPTURE_DEVICE      = 0                  # <-- CHANGE IF NEEDED (index of hw:0,0)
CAPTURE_RATE        = 48000              # native hardware sample rate
DECIM_FACTOR        = 3                  # 48000 / 3 = 16000 = SAMPLE_RATE
# IMPORTANT: this card only delivers full-rate audio at a 1024-frame period.
# blocksize=0 (driver default) or 1536 made ALSA trickle tiny reads (~384
# samp/s).  1024 is the value the cap_rate.py probe measured at a solid
# 48000 samp/s, so pin it.  read_chunk accumulates these into output chunks.
CAPTURE_BLOCKSIZE   = 1024               # <-- CHANGE IF NEEDED (frames per ALSA read)
# Back-compat alias (no longer used by the pipeline):
ALSA_DEVICE         = CAPTURE_DEVICE

# ── Microphone Array ─────────────────────────────────────────────────────────────
MIC_SEPARATION_M    = 0.065       # metres — measure your actual glasses frame
SPEED_OF_SOUND_MS   = 343.0

# ── SRP-PHAT / DOA ───────────────────────────────────────────────────────────────
MAX_DELAY_SAMPLES   = int((MIC_SEPARATION_M / SPEED_OF_SOUND_MS) * SAMPLE_RATE)
FFT_SIZE            = 2048
DOA_WINDOW_SEC      = 0.3
DOA_SMOOTHING       = 0.5
BEAMFORMER_CONFIDENCE_THRESHOLD = 2.0

# ── Beamformer ───────────────────────────────────────────────────────────────────
BEAM_GAIN           = 2.0

# ── Noise Reducer Selection ──────────────────────────────────────────────────────
# False → noise_reducer.py          (original Wiener filter — stable, lighter)
# True  → noise_reducer_improved.py (MMSE-LSA + decision-directed SNR + speech
#         presence probability — more natural speech, better fricative
#         preservation, slightly more CPU)
# Both expose the same WienerFilter class, so only this flag changes which is used.
USE_IMPROVED_NOISE_REDUCER = True

# ── STT-Preservation Mode ────────────────────────────────────────────────────────
# When True the improved MMSE-LSA reducer uses deeper reduction, adaptive
# frame-level floor modulation, a noise gate for silent frames, and wider
# speech-band protection — all designed to deliver clean audio to speech-to-text
# models (Whisper, etc.) without damaging fricatives, onsets, or low-energy
# phonemes.
STT_MODE = True

# ── Wiener Filter Noise Reduction ────────────────────────────────────────────────
# Shared by both reducers (the improved one ignores WIENER_OVERESTIMATE).
# Set NOISE_REDUCE_ENABLED = False to bypass noise reduction entirely (raw audio).
NOISE_REDUCE_ENABLED  = True
NOISE_FLOOR_DECAY     = 0.998
WIENER_OVERESTIMATE   = 1.5
MAX_REDUCTION_DB      = 20.0     # 12 dB for listening, 20 dB for STT
SPECTRAL_FLOOR        = 0.25
CALIB_SEC             = 2.0       # seconds of silence recorded at startup

# ── Bluetooth RFCOMM Stream ──────────────────────────────────────────────────────
# The RPi listens on an RFCOMM channel and (in BlueZ compat mode) publishes a
# Serial Port Profile SDP record.  The EchoVision phone app pairs with the RPi
# once via bluetoothctl, then connects over SPP and receives newline-delimited
# base64 frames of continuous PCM16 mono audio.
BT_SERVICE_NAME     = "SmartGlassesAudio"
BT_RFCOMM_CHANNEL   = 1           # 1–30; auto-selected if the channel is busy

# ── Output Audio Format ──────────────────────────────────────────────────────────
OUT_SAMPLE_RATE     = 16000       # Hz
OUT_CHANNELS        = 1           # mono
OUT_BITS            = 16          # PCM16

# ── Logging ──────────────────────────────────────────────────────────────────────
LOG_LEVEL           = "INFO"
