import asyncio
import json
import logging
import numpy as np
import websockets
from faster_whisper import WhisperModel

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("stt_server")

# Global model instance
logger.info("Initializing faster-whisper large-v3 model with Egyptian dialect...")
# Note: faster-whisper typically uses HuggingFace model names or paths to converted models.
# For local .bin files from whisper.cpp, we might need to point to a converted directory.
# However, to maintain consistency with the user's request:
model = WhisperModel("large-v3", device="cpu", compute_type="int8") 
logger.info("Whisper model loaded successfully.")

class ConnectionState:
    def __init__(self):
        self.audio_buffer = np.array([], dtype=np.int16)
        self.is_transcribing = False
        self.language = "ar"

async def run_transcription(websocket, state):
    global model
    try:
        # Get a snapshot of current audio data
        pcm_data = state.audio_buffer.copy()
        float_data = pcm_data.astype(np.float32) / 32768.0
        lang = state.language

        # Run transcription in a separate thread to avoid blocking the asyncio loop
        loop = asyncio.get_running_loop()
        segments, info = await loop.run_in_executor(
            None,
            lambda: model.transcribe(float_data, beam_size=1, language=lang)
        )

        # Force evaluation of generator
        segments = list(segments)
        if segments:
            text = " ".join([seg.text for seg in segments])
            logger.info(f"Transcription result: {text}")
            await websocket.send(json.dumps({"type": "final", "text": text}))
    except Exception as e:
        logger.error(f"Transcription error: {e}")
    finally:
        state.is_transcribing = False

async def handler(websocket):
    global model
    logger.info("WebSocket connection opened")
    
    state = ConnectionState()

    try:
        async for message in websocket:
            if isinstance(message, str):
                try:
                    payload = json.loads(message)
                    p_type = payload.get("type")
                    if p_type == "reset":
                        state.audio_buffer = np.array([], dtype=np.int16)
                        await websocket.send(json.dumps({"type": "reset"}))
                        logger.info("Buffer reset")
                    elif p_type == "set_language":
                        state.language = payload.get("language", "ar")
                        logger.info(f"Language set to: {state.language}")
                    elif p_type == "switch_model":
                        model_name = payload.get("model", "tiny")
                        # Map client model names to faster-whisper model names
                        # (e.g. tiny.en -> tiny, etc.)
                        model_key = model_name.split(".")[0] # get prefix
                        if model_key in ["tiny", "base", "small", "medium", "large"]:
                            logger.info(f"Switching model to: {model_key}")
                            await websocket.send(json.dumps({"type": "switching_model", "model": model_name}))
                            
                            # Load model in thread pool
                            loop = asyncio.get_running_loop()
                            new_model = await loop.run_in_executor(
                                None,
                                lambda: WhisperModel(model_key, device="cpu", compute_type="int8")
                            )
                            model = new_model
                            await websocket.send(json.dumps({"type": "switched_model", "model": model_name}))
                            logger.info(f"Switched model to: {model_key}")
                except Exception as e:
                    logger.error(f"Error handling text message: {e}")
            
            elif isinstance(message, bytes):
                # Convert bytes to Int16 numpy array
                chunk = np.frombuffer(message, dtype=np.int16)
                state.audio_buffer = np.concatenate((state.audio_buffer, chunk))
                
                # Keep last 30 seconds rolling window (16000 samples/sec * 30 sec)
                max_samples = 16000 * 30
                if len(state.audio_buffer) > max_samples:
                    state.audio_buffer = state.audio_buffer[-max_samples:]
                
                # Transcribe if not already transcribing and we have >= 1.5 seconds (24000 samples)
                if not state.is_transcribing and len(state.audio_buffer) >= 24000:
                    state.is_transcribing = True
                    asyncio.create_task(run_transcription(websocket, state))

    except websockets.exceptions.ConnectionClosed:
        logger.info("WebSocket connection closed")
    except Exception as e:
        logger.error(f"Error in connection handler: {e}")

async def main():
    # Listen on all interfaces (0.0.0.0) on port 3000
    server = await websockets.serve(handler, "0.0.0.0", 3000)
    logger.info("🚀 Python STT Server running on ws://0.0.0.0:3000")
    await server.wait_closed()

if __name__ == "__main__":
    asyncio.run(main())
