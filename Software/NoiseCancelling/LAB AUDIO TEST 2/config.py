# config.py — Settings for the audio quality tester

# ── Audio ────────────────────────────────────────────────────────────────────────
SAMPLE_RATE         = 16000
CHUNK_FRAMES        = 512

# ── Microphone array ─────────────────────────────────────────────────────────────
MIC_SEPARATION_M    = 0.065     # metres between the two mics (6.5 cm)
SPEED_OF_SOUND_MS   = 343.0
MAX_DELAY_SAMPLES   = int((MIC_SEPARATION_M / SPEED_OF_SOUND_MS) * SAMPLE_RATE)

# ── SRP-PHAT / DOA ───────────────────────────────────────────────────────────────
FFT_SIZE            = 2048
DOA_WINDOW_SEC      = 0.3
DOA_SMOOTHING       = 0.5

# GCC-PHAT confidence above which the delay-and-sum beamformer is activated.
# 2.0 = reliable stereo separation → beamform
# <2.0 = channels nearly identical (mono device) → skip beamformer
BEAMFORMER_CONFIDENCE_THRESHOLD = 2.0

# ── Beamformer ───────────────────────────────────────────────────────────────────
BEAM_GAIN           = 2.0

# ── Noise reduction (Wiener filter) ──────────────────────────────────────────────
NOISE_REDUCE_ENABLED = True

# NOISE_FLOOR_DECAY: how fast the noise floor estimate adapts during quiet frames.
#   0.999 = very stable (good for constant hum / fans)
#   0.990 = adapts faster (good for varying backgrounds)
NOISE_FLOOR_DECAY    = 0.998

# WIENER_OVERESTIMATE: multiply the calibrated noise floor by this factor
#   before computing Wiener gains. Values > 1 make noise reduction slightly
#   more aggressive. Keep between 1.0 and 2.0.
#   1.0 = exact noise floor estimate (conservative)
#   1.5 = 50% over-estimate (recommended — compensates for noise floor variability)
WIENER_OVERESTIMATE  = 1.5

# MAX_REDUCTION_DB: hard cap on how much any frequency bin can be attenuated.
#   This is the single safeguard against silence artefacts — no bin can ever
#   be reduced by more than this many dB regardless of its SNR.
#   6  dB = very gentle (light noise reduction)
#   12 dB = moderate (recommended default)
#   20 dB = aggressive (may cause musical noise in quiet rooms)
MAX_REDUCTION_DB     = 12.0

# SPECTRAL_FLOOR: minimum gain applied to every bin (as a fraction of 1.0).
#   Acts as a second safety net on top of MAX_REDUCTION_DB.
#   0.25 = keep at least 25% of every bin's amplitude (-12 dB max, consistent
#          with MAX_REDUCTION_DB=12)
SPECTRAL_FLOOR       = 0.25