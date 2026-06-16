"""
Arabic Sign Language — WebSocket API Server
=============================================
Usage:
    python asl_server.py [--port 8001] [--model ...] [--class_map ...]
"""

import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
os.environ['GLOG_minloglevel'] = '2'
os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'
os.environ['ABSL_MIN_LOG_LEVEL'] = '3'
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'

# ── Load .env manually (no dotenv dependency) ───────────────────────────────
_env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
if os.path.exists(_env_path):
    with open(_env_path) as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith('#') and '=' in _line:
                _k, _v = _line.split('=', 1)
                os.environ.setdefault(_k.strip(), _v.strip().strip('"\''))

_old_stderr = os.dup(2)
_devnull = os.open(os.devnull, os.O_WRONLY)
os.dup2(_devnull, 2)
os.close(_devnull)

import asyncio
import argparse
import json
import io
import time
import base64
from collections import deque

import cv2
import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Body
import uvicorn

# Import shared logic
from asl_logic import SignLanguageProcessor, speak_arabic_bytes

def log(msg: str):
    t = time.strftime('%H:%M:%S')
    print(f'[{t}] {msg}', flush=True)

parser = argparse.ArgumentParser()
parser.add_argument('--port',      type=int, default=8001)
parser.add_argument('--host',      default='0.0.0.0')
parser.add_argument('--model',     default='arabic_asl_model.keras')
parser.add_argument('--class_map', default='class_map.json')
parser.add_argument('--landmarker', default='hand_landmarker.task')
parser.add_argument('--gemini_key', default=None)
parser.add_argument('--pause',     type=float, default=2.0)
parser.add_argument('--confidence',type=float, default=0.3)
parser.add_argument('--stable',    type=int,   default=8)
parser.add_argument('--verbose', action='store_true')
parser.add_argument('--rotate',    type=int,   default=0, choices=[0, -90, 90],
                    help='Rotate frame: 0=normal, 90=clockwise, -90=counter-clockwise')
args = parser.parse_args()

ROTATION_MAP = {0: None, 90: cv2.ROTATE_90_CLOCKWISE, -90: cv2.ROTATE_90_COUNTERCLOCKWISE}
rotate_op = ROTATION_MAP[args.rotate]

script_dir = os.path.dirname(os.path.abspath(__file__))
model_path = os.path.join(script_dir, args.model)
class_map_path = os.path.join(script_dir, args.class_map)
landmarker_path = os.path.join(script_dir, args.landmarker)
dictionary_path = os.path.join(script_dir, 'arabic_words.json')

# ── Initialize Shared Logic ───────────────────────────────────────────────────
log('Initializing Sign Language Processor...')
gemini_key = args.gemini_key or os.environ.get('GEMINI_API_KEY')
processor = SignLanguageProcessor(
    model_path=model_path,
    class_map_path=class_map_path,
    landmarker_path=landmarker_path,
    dictionary_path=dictionary_path,
    gemini_key=gemini_key
)
log(f'Processor ready ({processor.num_classes} classes)')

os.dup2(_old_stderr, 2)
os.close(_old_stderr)

app = FastAPI()

viewer_connections: set[WebSocket] = set()
clear_requested = False
current_model = 'gemini-2.5-flash'

async def broadcast_event(event: dict):
    for v in list(viewer_connections):
        try:
            await v.send_json(event)
        except Exception:
            viewer_connections.discard(v)

@app.post('/clear')
async def clear_buffer():
    global clear_requested
    clear_requested = True
    await broadcast_event({'type': 'buffer_cleared'})
    return {'ok': True}

@app.post('/speak')
async def speak_text(data: dict = Body(...)):
    text = data.get('text', '')
    if len(text) > 500:
        return {'audio_base64': '', 'error': 'Text too long (max 500 chars)'}
    audio = speak_arabic_bytes(text)
    if audio:
        return {'audio_base64': base64.b64encode(audio).decode()}
    return {'audio_base64': ''}

@app.websocket('/ws/events')
async def ws_events(ws: WebSocket):
    await ws.accept()
    viewer_connections.add(ws)
    log('ASL viewer connected')
    await ws.send_json({"type": "config", "rotate": args.rotate})
    try:
        while True:
            data = await ws.receive_text()
            try:
                msg = json.loads(data)
                if msg.get('cmd') == 'clear':
                    global clear_requested
                    clear_requested = True
                    await broadcast_event({'type': 'buffer_cleared'})
                    await broadcast_event({'type': 'sentence_updated', 'sentence': []})
                elif msg.get('cmd') == 'set_model':
                    global current_model
                    model_name = msg.get('model', 'gemini-2.5-flash')
                    if model_name in ('gemini-2.5-flash', 'gemini-2.0-flash', 'gemini-1.5-flash', 'disabled'):
                        current_model = model_name
                        log(f'Gemini model set to: {model_name}')
            except json.JSONDecodeError:
                pass
    except WebSocketDisconnect:
        viewer_connections.discard(ws)
        log('ASL viewer disconnected')
    except Exception:
        viewer_connections.discard(ws)

@app.websocket('/ws')
async def ws_endpoint(ws: WebSocket):
    await ws.accept()
    log('ASL client connected')
    await ws.send_json({"type": "config", "rotate": args.rotate})

    letter_buffer = []
    sentence: list[str] = []
    stability_queue = deque(maxlen=args.stable)
    last_hand_time = time.time()
    gemini_pending = False
    gemini_running = False
    last_gemini_buffer_len = 0

    try:
        while True:
            global clear_requested
            if clear_requested:
                letter_buffer.clear()
                sentence.clear()
                stability_queue.clear()
                gemini_pending = False
                last_gemini_buffer_len = 0
                clear_requested = False
                await broadcast_event({'type': 'sentence_updated', 'sentence': []})

            data = await ws.receive_json()

            if 'cmd' in data:
                cmd = data['cmd']
                if cmd == 'clear':
                    letter_buffer.clear()
                    sentence.clear()
                    stability_queue.clear()
                    gemini_pending = False
                    last_gemini_buffer_len = 0
                    event = {'type': 'buffer_cleared'}
                    await ws.send_json(event)
                    await broadcast_event(event)
                    sent_event = {'type': 'sentence_updated', 'sentence': []}
                    await ws.send_json(sent_event)
                    await broadcast_event(sent_event)
                elif cmd == 'get_buffer':
                    await ws.send_json({'type': 'buffer', 'letters': list(letter_buffer)})
                elif cmd == 'speak':
                    audio = speak_arabic_bytes(data.get('text', ''))
                    if audio:
                        await ws.send_bytes(audio)
                continue

            img_data = data.get('image')
            if not img_data:
                continue

            try:
                img_bytes = base64.b64decode(img_data)
                np_arr = np.frombuffer(img_bytes, np.uint8)
                frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
            except Exception as e:
                await ws.send_json({'type': 'error', 'message': f'Image decode failed: {e}'})
                continue

            if frame is None:
                await ws.send_json({'type': 'error', 'message': 'Invalid image data'})
                continue

            frame = cv2.flip(frame, 1)
            if rotate_op is not None:
                frame = cv2.rotate(frame, rotate_op)
            now = time.time()
            vec, raw_landmarks = processor.extract_landmarks(frame)

            if vec is not None:
                last_hand_time = now
                gemini_pending = True

                letter_name, arabic_letter, confidence = processor.predict_letter(vec)

                if args.verbose:
                    log(f'PRED: {letter_name}/{arabic_letter} conf={confidence:.3f}')

                response = {
                    'type': 'prediction',
                    'letter': arabic_letter,
                    'letter_en': letter_name,
                    'confidence': confidence,
                    'timestamp': now,
                }

                if confidence >= args.confidence:
                    stability_queue.append(arabic_letter)
                    if len(stability_queue) == args.stable and len(set(stability_queue)) == 1:
                        letter_buffer.append(letter_name)
                        stability_queue.clear()
                        response['buffer'] = list(letter_buffer)
                        response['buffer_updated'] = True
                else:
                    stability_queue.clear()

                await ws.send_json(response)
                await broadcast_event(response)

            else:
                elapsed = now - last_hand_time
                remaining = max(0.0, args.pause - elapsed)

                if letter_buffer and gemini_pending and elapsed >= args.pause and not gemini_running and len(letter_buffer) > last_gemini_buffer_len:
                    gemini_running = True
                    result = processor.process_buffer(letter_buffer, gemini_model=current_model)
                    gemini_running = False

                    word_result = {
                        'type': 'word_suggestion',
                        'letters': list(letter_buffer),
                        'arabic': result.get('arabic', ''),
                        'english': result.get('english', ''),
                    }

                    audio = speak_arabic_bytes(result.get('arabic', ''))
                    if audio:
                        word_result['audio_base64'] = base64.b64encode(audio).decode()
                        await ws.send_bytes(audio)

                    await ws.send_json(word_result)
                    await broadcast_event(word_result)

                    sentence.append(result.get('arabic', processor.letters_to_arabic(letter_buffer)))
                    letter_buffer.clear()
                    stability_queue.clear()
                    gemini_pending = False
                    last_gemini_buffer_len = 0
                    sent_event = {'type': 'sentence_updated', 'sentence': list(sentence)}
                    await ws.send_json(sent_event)
                    await broadcast_event(sent_event)

                no_hand_event = {
                    'type': 'no_hand',
                    'elapsed': elapsed,
                    'remaining': remaining,
                    'buffer_size': len(letter_buffer),
                }
                await ws.send_json(no_hand_event)
                await broadcast_event(no_hand_event)

    except WebSocketDisconnect:
        log('ASL client connected')
    except Exception as e:
        log(f'WebSocket error: {e}')

if __name__ == '__main__':
    log(f'Starting ASL server on {args.host}:{args.port}')
    try:
        uvicorn.run(app, host=args.host, port=args.port, log_level='warning')
    finally:
        processor.close()
