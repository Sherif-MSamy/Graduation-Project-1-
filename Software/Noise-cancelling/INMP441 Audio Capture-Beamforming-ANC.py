import numpy as np
import sounddevice as sd
from queue import Queue

# ======================
# INMP441 CONFIG
# ======================
FS = 16000
CHANNELS = 2           # Stereo I2S
CHUNK = 512            # 32 ms
MIC_DISTANCE_CM = 4    # physical spacing
SPEED_SOUND = 343

audio_queue = Queue()

# ======================
# LMS Filter
# ======================
class LMS:
    def __init__(self, order=48, mu=0.0008):
        self.w = np.zeros(order)
        self.mu = mu
        self.order = order

    def run(self, d, x):
        y = np.zeros(len(d))
        for n in range(self.order, len(d)):
            xn = x[n-self.order:n][::-1]
            y_hat = np.dot(self.w, xn)
            e = d[n] - y_hat
            self.w += self.mu * e * xn
            y[n] = e
        return y

lms = LMS()

# ======================
# Delay (bounded for INMP441)
# ======================
def delay_and_sum(left, right):
    max_delay = int((MIC_DISTANCE_CM / 100) / SPEED_SOUND * FS)
    delays = range(-max_delay, max_delay + 1)

    best_delay = 0
    max_energy = 0

    for d in delays:
        shifted = np.roll(right, d)
        energy = np.sum((left + shifted) ** 2)
        if energy > max_energy:
            max_energy = energy
            best_delay = d

    aligned = np.roll(right, best_delay)
    return (left + aligned) * 0.5


# ======================
# AUDIO CALLBACK
# ======================
def callback(indata, frames, time, status):
    if status:
        print(status)

    left = indata[:, 0]
    right = indata[:, 1]

    # Beamforming
    beam = delay_and_sum(left, right)

    # ANC (right mic as noise reference)
    clean = lms.run(beam, right)

    # Normalize for Whisper
    clean /= np.max(np.abs(clean) + 1e-9)

    audio_queue.put(clean.astype(np.float32))


# ======================
# START STREAM
# ======================
stream = sd.InputStream(
    samplerate=FS,
    channels=CHANNELS,
    dtype='float32',
    blocksize=CHUNK,
    callback=callback
)

stream.start()
print("🎧 INMP441 dual-mic streaming active")
