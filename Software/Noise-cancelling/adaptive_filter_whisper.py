import pyaudio
import numpy as np
import threading
import queue
import time
from faster_whisper import WhisperModel

# --- Configuration for 2x INMP441 ---
CHUNK = 1024             # Buffer size
FORMAT = pyaudio.paInt32 # INMP441 is 24-bit packed in 32-bit
CHANNELS = 2             # Stereo (Left=Speech, Right=Noise Ref)
RATE = 16000             # Whisper standard sample rate
FILTER_ORDER = 32        # Length of LMS filter (Lower = Faster for Pi Zero)
MU = 0.005               # Learning rate (Step size)

# AI Model settings
MODEL_SIZE = "tiny.en" 
COMPUTE_TYPE = "int8" 

class LMSStreamer:
    def __init__(self):
        self.p = pyaudio.PyAudio()
        self.running = False
        self.audio_queue = queue.Queue()
        
        # Initialize Whisper
        print(f"Loading Whisper {MODEL_SIZE}...")
        self.model = WhisperModel(MODEL_SIZE, device="cpu", compute_type=COMPUTE_TYPE)
        print("Model loaded.")

    def lms_filter(self, primary, reference, weights):
        """
        Applies Least Mean Squares (LMS) adaptive filtering.
        primary: The mic with speech + noise (Left)
        reference: The mic with mostly noise (Right)
        weights: The current filter coefficients
        """
        n_samples = len(primary)
        output = np.zeros(n_samples)
        e = np.zeros(n_samples)
        
        # Buffer for the filter memory
        ref_buffer = np.zeros(FILTER_ORDER)
        
        # Note: Pure Python loops are slow. On Pi Zero, keep FILTER_ORDER small (16-32).
        # We iterate through the chunk sample by sample.
        for n in range(n_samples):
            # Shift buffer and add new reference sample
            ref_buffer = np.roll(ref_buffer, 1)
            ref_buffer[0] = reference[n]
            
            # 1. Estimate Noise (Dot product of weights and reference)
            noise_est = np.dot(weights, ref_buffer)
            
            # 2. Calculate Error (Primary - Estimated Noise)
            # This 'error' is actually the Clean Speech we want!
            e[n] = primary[n] - noise_est
            output[n] = e[n]
            
            # 3. Update Weights (Adapt to changing noise)
            weights = weights + 2 * MU * e[n] * ref_buffer
            
        return output, weights

    def process_audio_thread(self):
        stream = self.p.open(format=FORMAT,
                             channels=CHANNELS,
                             rate=RATE,
                             input=True,
                             frames_per_buffer=CHUNK)
        
        print("--- Stereo LMS Noise Cancellation Started ---")
        
        # Initialize filter weights
        weights = np.zeros(FILTER_ORDER)
        
        while self.running:
            try:
                raw_data = stream.read(CHUNK, exception_on_overflow=False)
                audio_data = np.frombuffer(raw_data, dtype=np.int32)

                # 1. Split Stereo Channels (INMP441 Specifics)
                # Left Mic (Pin L/R = GND) -> Primary Speech
                primary_raw = audio_data[0::2]
                
                # Right Mic (Pin L/R = VDD) -> Noise Reference
                reference_raw = audio_data[1::2]
                
                # Normalize to float (-1.0 to 1.0)
                # INMP441 24-bit data is left-aligned in 32-bit int. 
                # Dividing by 2^31 gives correct float range.
                prim_float = primary_raw.astype(np.float32) / 2147483648.0
                ref_float = reference_raw.astype(np.float32) / 2147483648.0

                # 2. Apply LMS Algorithm
                # This removes the noise found in 'ref_float' from 'prim_float'
                clean_audio, weights = self.lms_filter(prim_float, ref_float, weights)

                # 3. Push Clean Audio to Whisper Queue
                self.audio_queue.put(clean_audio.astype(np.float32))
                
            except Exception as e:
                print(f"Audio Error: {e}")
                break
        
        stream.stop_stream()
        stream.close()

    def transcribe_loop(self):
        accumulated_audio = np.array([], dtype=np.float32)
        while self.running:
            if not self.audio_queue.empty():
                chunk = self.audio_queue.get()
                accumulated_audio = np.concatenate((accumulated_audio, chunk))
                
                # Process every 3 seconds of audio
                if len(accumulated_audio) >= RATE * 3:
                    segments, info = self.model.transcribe(
                        accumulated_audio, 
                        beam_size=1, # Faster inference
                        language="en",
                        condition_on_previous_text=False
                    )
                    
                    text_output = "".join([s.text for s in segments])
                    if text_output.strip():
                        print(f"Transcript: {text_output.strip()}")
                    
                    accumulated_audio = np.array([], dtype=np.float32)
            else:
                time.sleep(0.01)

    def start(self):
        self.running = True
        t_audio = threading.Thread(target=self.process_audio_thread)
        t_ai = threading.Thread(target=self.transcribe_loop)
        
        t_audio.start()
        t_ai.start()
        
        try:
            while self.running:
                time.sleep(1)
        except KeyboardInterrupt:
            self.running = False
            self.p.terminate()

if __name__ == "__main__":
    app = LMSStreamer()
    app.start()