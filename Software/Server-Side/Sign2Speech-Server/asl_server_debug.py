"""
Arabic Sign Language — WebSocket API Server
=============================================
Usage:
    python asl_server.py [--port 8001] [--model ...] [--class_map ...]
"""

import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
#os.environ['GLOG_minloglevel'] = '2'
#os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'
#os.environ['ABSL_MIN_LOG_LEVEL'] = '3'
#os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'

# ── Load .env manually (no dotenv dependency) ───────────────────────────────
_env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
if os.path.exists(_env_path):
    with open(_env_path) as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith('#') and '=' in _line:
                _k, _v = _line.split('=', 1)
                os.environ.setdefault(_k.strip(), _v.strip().strip('"\''))

#
#_old_stderr = os.dup(2)
#_devnull = os.open(os.devnull, os.O_WRONLY)
#os.dup2(_devnull, 2)
#os.close(_devnull)
#
#import asyncio
import argparse
import json
import sys
import io
import os
import time
import base64
from collections import deque

import cv2
import numpy as np
import tensorflow as tf
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision
from google import genai
from google.genai import types
from google.genai import errors as genai_errors
from gtts import gTTS
import pygame

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Body
import uvicorn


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

CLASS_TO_ARABIC = {
    'Ain': 'ع', 'Al': 'ا', 'Alef': 'ا', 'Beh': 'ب',
    'Dad': 'ض', 'Dal': 'د', 'Feh': 'ف', 'Ghain': 'غ',
    'Hah': 'ح', 'Heh': 'ه', 'Jeem': 'ج', 'Kaf': 'ك',
    'Khah': 'خ', 'Laa': 'لا', 'Lam': 'ل', 'Meem': 'م',
    'Noon': 'ن', 'Qaf': 'ق', 'Reh': 'ر', 'Sad': 'ص',
    'Seen': 'س', 'Sheen': 'ش', 'Tah': 'ط', 'Teh': 'ت',
    'Teh_Marbuta': 'ة', 'Thal': 'ذ', 'Theh': 'ث',
    'Waw': 'و', 'Yeh': 'ي', 'Zah': 'ظ', 'Zain': 'ز'
}

def class_to_arabic(name):
    return CLASS_TO_ARABIC.get(name, name)

def letters_to_arabic(letters):
    return ''.join(CLASS_TO_ARABIC.get(l, l) for l in letters)

_ALEF_TABLE = str.maketrans('أإآ', 'ااا')

def norm(s):
    return s.translate(_ALEF_TABLE)

class WordTrie:
    def __init__(self, path):
        self.words = {}
        self._norm_words = {}
        if os.path.exists(path):
            with open(path, encoding='utf-8') as f:
                raw = json.load(f)
                for arabic, english in raw.items():
                    self.words[arabic] = english
                    self._norm_words.setdefault(norm(arabic), arabic)
            log(f'Loaded {len(self.words)} dictionary words')
        else:
            log(f'Dictionary not found: {path}')

    @staticmethod
    def _lev(a, b):
        m, n = len(a), len(b)
        dp = list(range(n + 1))
        for i in range(1, m + 1):
            prev, dp[0] = dp[0], i
            for j in range(1, n + 1):
                cost = 0 if a[i - 1] == b[j - 1] else 1
                prev, dp[j] = dp[j], min(dp[j] + 1, prev + 1, dp[j - 1] + cost)
        return dp[n]

    def search(self, letters_str):
        if not letters_str:
            return None
        n = norm(letters_str)

        if n in self._norm_words:
            orig = self._norm_words[n]
            return {"arabic": orig, "english": self.words[orig]}

        best = None
        best_dist = float('inf')
        for ni, orig in self._norm_words.items():
            if n in ni or ni in n:
                d = abs(len(ni) - len(n))
                if d < best_dist:
                    best_dist = d
                    best = orig

        if best is None:
            for ni, orig in self._norm_words.items():
                if abs(len(ni) - len(n)) <= 1:
                    d = self._lev(n, ni)
                    if d <= 1 and d < best_dist:
                        best_dist = d
                        best = orig

        if best:
            return {"arabic": best, "english": self.words[best]}
        return None

script_dir = os.path.dirname(os.path.abspath(__file__))
model_path = os.path.join(script_dir, args.model)
class_map_path = os.path.join(script_dir, args.class_map)
landmarker_path = os.path.join(script_dir, args.landmarker)

with open(class_map_path, encoding='utf-8') as f:
    class_map = json.load(f)
num_classes = len(class_map)

model = tf.keras.Sequential([
    tf.keras.layers.Input(shape=(63,)),
    tf.keras.layers.BatchNormalization(),
    tf.keras.layers.Dense(256, activation='relu'),
    tf.keras.layers.Dropout(0.4),
    tf.keras.layers.Dense(128, activation='relu'),
    tf.keras.layers.Dropout(0.3),
    tf.keras.layers.Dense(64,  activation='relu'),
    tf.keras.layers.Dropout(0.2),
    tf.keras.layers.Dense(num_classes, activation='softmax'),
])
model.build((None, 63))
model.load_weights(model_path)
log(f'Model loaded  ({num_classes} classes)')

api_key = args.gemini_key or os.environ.get('GEMINI_API_KEY')
if api_key:
    genai_client = genai.Client(api_key=api_key)
    log('Gemini ready')
else:
    genai_client = None
    log('No Gemini key set -- word suggestion disabled')

pygame.mixer.init()

base_options = mp_python.BaseOptions(model_asset_path=landmarker_path)
options = vision.HandLandmarkerOptions(
    base_options=base_options,
    num_hands=1,
    min_hand_detection_confidence=0.6,
    min_hand_presence_confidence=0.5,
    min_tracking_confidence=0.5)
detector = vision.HandLandmarker.create_from_options(options)

# ── Local dictionary ───────────────────────────────────────────────────────────
_dictionary_path = os.path.join(script_dir, 'arabic_words.json')
word_trie = WordTrie(_dictionary_path)

os.dup2(_old_stderr, 2)
os.close(_old_stderr)


def extract_landmarks(img_bgr):
    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=img_rgb)
    result = detector.detect(mp_image)
    if result.hand_landmarks:
        lm = result.hand_landmarks[0]
        wrist = lm[0]
        vec = []
        for pt in lm:
            vec.extend([pt.x - wrist.x, pt.y - wrist.y, pt.z - wrist.z])
        return np.array(vec, dtype=np.float32), result.hand_landmarks[0]
    return None, None


def predict_letter(vec):
    probs = np.array(model.predict(vec[np.newaxis], verbose=0)).flatten()
    idx = int(np.argmax(probs))
    name = class_map[str(idx)]
    return name, class_to_arabic(name), float(probs[idx])


def ask_gemini(arabic_str):
    global current_model
    if not arabic_str or not genai_client or current_model == 'disabled':
        return {"arabic": arabic_str, "english": ""}
    prompt = f"""Given these Arabic letters: {arabic_str}
Suggest the single most likely intended Arabic word.
- The letters may contain recognition errors (letter substitutions or repeats).
- Suggest the closest real Arabic word even if letters don't match exactly.
- Reply in JSON only: {{"arabic": "...", "english": "..."}}"""
    try:
        response = genai_client.models.generate_content(
            model=current_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.1,
                max_output_tokens=1000
            )
        )
        if not response or not response.text:
            return {"arabic": arabic_str, "english": ""}
        raw = response.text.strip()
        raw = raw.removeprefix('```json').removeprefix('```')
        idx = raw.rfind('```')
        if idx != -1:
            raw = raw[:idx].strip()
        return json.loads(raw)
    except json.JSONDecodeError as e:
        log(f'Gemini JSON parse error: {e} | raw: {raw!r}')
        return {"arabic": arabic_str, "english": ""}
    except genai_errors.ServerError as e:
        log(f'Gemini 429/server error: {e}')
        return {"arabic": arabic_str, "english": ""}
    except Exception as e:
        log(f'Gemini error: {e}')
        return {"arabic": arabic_str, "english": ""}


def speak_arabic(text):
    if not text or not text.strip():
        return None
    try:
        tts = gTTS(text=text, lang='ar')
        buf = io.BytesIO()
        tts.write_to_fp(buf)
        buf.seek(0)
        return buf.read()
    except Exception as e:
        log(f'TTS error: {e}')
        return None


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
    audio = speak_arabic(text)
    if audio:
        return {'audio_base64': base64.b64encode(audio).decode()}
    return {'audio_base64': ''}


@app.websocket('/ws/events')
async def ws_events(ws: WebSocket):
    await ws.accept()
    viewer_connections.add(ws)
    log('ASL viewer connected')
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
                    model = msg.get('model', 'gemini-2.5-flash')
                    if model in ('gemini-2.5-flash', 'gemini-2.0-flash', 'gemini-1.5-flash', 'disabled'):
                        current_model = model
                        log(f'Gemini model set to: {model}')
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
                    audio = speak_arabic(data.get('text', ''))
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
            vec, raw_landmarks = extract_landmarks(frame)

            if vec is not None:
                last_hand_time = now
                gemini_pending = True

                letter, arabic_letter, confidence = predict_letter(vec)

                if args.verbose:
                    import sys
                    log(f'PRED: {letter}/{arabic_letter} conf={confidence:.3f} '
                        f'vec=[{vec[0]:.3f} {vec[1]:.3f} {vec[2]:.3f} ... {vec[-3]:.3f} {vec[-2]:.3f} {vec[-1]:.3f}]')

                response = {
                    'type': 'prediction',
                    'letter': arabic_letter,
                    'letter_en': letter,
                    'confidence': confidence,
                    'timestamp': now,
                }

                if confidence >= args.confidence:
                    stability_queue.append(arabic_letter)
                    if len(stability_queue) == args.stable and len(set(stability_queue)) == 1:
                        letter_buffer.append(arabic_letter)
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
                    arabic_str = letters_to_arabic(letter_buffer)
                    result = word_trie.search(arabic_str)
                    if not result:
                        result = ask_gemini(arabic_str)
                    if not result:
                        result = {"arabic": arabic_str, "english": ""}
                    gemini_running = False

                    word_result = {
                        'type': 'word_suggestion',
                        'letters': list(letter_buffer),
                        'arabic': result.get('arabic', ''),
                        'english': result.get('english', ''),
                    }

                    audio = speak_arabic(result.get('arabic', ''))
                    if audio:
                        word_result['audio_base64'] = base64.b64encode(audio).decode()
                        await ws.send_bytes(audio)

                    await ws.send_json(word_result)
                    await broadcast_event(word_result)

                    sentence.append(result.get('arabic', arabic_str))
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
        log('ASL client disconnected')
    except Exception as e:
        log(f'WebSocket error: {e}')


if __name__ == '__main__':
    log(f'Starting ASL server on {args.host}:{args.port}')
    uvicorn.run(app, host=args.host, port=args.port, log_level='warning')
