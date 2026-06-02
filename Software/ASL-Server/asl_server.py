"""
Arabic Sign Language — WebSocket API Server
=============================================
Usage:
    python asl_server.py [--port 8001] [--model ...] [--class_map ...]
"""

import asyncio
import argparse
import json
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
from gtts import gTTS
import pygame

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
import uvicorn

parser = argparse.ArgumentParser()
parser.add_argument('--port',      type=int, default=8001)
parser.add_argument('--host',      default='0.0.0.0')
parser.add_argument('--model',     default='arabic_asl_model.keras')
parser.add_argument('--class_map', default='class_map.json')
parser.add_argument('--landmarker', default='hand_landmarker.task')
parser.add_argument('--gemini_key', default=None)
parser.add_argument('--pause',     type=float, default=2.0)
parser.add_argument('--confidence',type=float, default=0.75)
parser.add_argument('--stable',    type=int,   default=12)
args = parser.parse_args()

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
print(f'Model loaded  ({num_classes} classes)')

api_key = args.gemini_key or os.environ.get('GEMINI_API_KEY')
if api_key:
    genai_client = genai.Client(api_key=api_key)
    print('Gemini ready')
else:
    genai_client = None
    print('No Gemini key set -- word suggestion disabled')

pygame.mixer.init()

base_options = mp_python.BaseOptions(model_asset_path=landmarker_path)
options = vision.HandLandmarkerOptions(
    base_options=base_options,
    num_hands=1,
    min_hand_detection_confidence=0.6,
    min_hand_presence_confidence=0.5,
    min_tracking_confidence=0.5)
detector = vision.HandLandmarker.create_from_options(options)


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
    if not arabic_str or not genai_client:
        return {"arabic": arabic_str, "english": ""}
    prompt = f"""Given these Arabic letters: {arabic_str}
Suggest the single most likely Arabic word. Account for repeated letters.
Reply in JSON only: {{"arabic": "...", "english": "..."}}"""
    try:
        response = genai_client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.1,
                max_output_tokens=30
            )
        )
        if not response or not response.text:
            return {"arabic": arabic_str, "english": ""}
        raw = response.text.strip()
        if raw.startswith('```'):
            raw = raw.split('\n', 1)[1].rsplit('```', 1)[0].strip()
        return json.loads(raw)
    except Exception as e:
        print(f'Gemini error: {e}')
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
        print(f'TTS error: {e}')
        return None


app = FastAPI()

viewer_connections: set[WebSocket] = set()
clear_requested = False

async def broadcast_event(event: dict):
    dead = set()
    for v in viewer_connections:
        try:
            await v.send_json(event)
        except Exception:
            dead.add(v)
    viewer_connections.difference_update(dead)


@app.post('/clear')
async def clear_buffer():
    global clear_requested
    clear_requested = True
    await broadcast_event({'type': 'buffer_cleared'})
    return {'ok': True}


@app.websocket('/ws/events')
async def ws_events(ws: WebSocket):
    await ws.accept()
    viewer_connections.add(ws)
    print('ASL viewer connected')
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        viewer_connections.discard(ws)
        print('ASL viewer disconnected')
    except Exception:
        viewer_connections.discard(ws)


@app.websocket('/ws')
async def ws_endpoint(ws: WebSocket):
    await ws.accept()
    print('ASL client connected')

    letter_buffer = []
    stability_queue = deque(maxlen=args.stable)
    last_hand_time = time.time()
    gemini_pending = False
    gemini_running = False

    try:
        while True:
            global clear_requested
            if clear_requested:
                letter_buffer.clear()
                stability_queue.clear()
                gemini_pending = False
                clear_requested = False

            data = await ws.receive_json()

            if 'cmd' in data:
                cmd = data['cmd']
                if cmd == 'clear':
                    letter_buffer.clear()
                    stability_queue.clear()
                    gemini_pending = False
                    event = {'type': 'buffer_cleared'}
                    await ws.send_json(event)
                    await broadcast_event(event)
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

            now = time.time()
            vec, raw_landmarks = extract_landmarks(frame)

            if vec is not None:
                last_hand_time = now
                gemini_pending = True

                letter, arabic_letter, confidence = predict_letter(vec)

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

                if letter_buffer and gemini_pending and elapsed >= args.pause and not gemini_running:
                    gemini_running = True
                    arabic_str = letters_to_arabic(letter_buffer)
                    result = ask_gemini(arabic_str)
                    gemini_running = False

                    word_result = {
                        'type': 'word_suggestion',
                        'letters': list(letter_buffer),
                        'arabic': result.get('arabic', ''),
                        'english': result.get('english', ''),
                    }
                    await ws.send_json(word_result)
                    await broadcast_event(word_result)

                    audio = speak_arabic(result.get('arabic', ''))
                    if audio:
                        await ws.send_bytes(audio)

                    letter_buffer.clear()
                    stability_queue.clear()
                    gemini_pending = False

                no_hand_event = {
                    'type': 'no_hand',
                    'elapsed': elapsed,
                    'remaining': remaining,
                    'buffer_size': len(letter_buffer),
                }
                await ws.send_json(no_hand_event)
                await broadcast_event(no_hand_event)

    except WebSocketDisconnect:
        print('ASL client disconnected')
    except Exception as e:
        print(f'WebSocket error: {e}')


if __name__ == '__main__':
    print(f'Starting ASL server on {args.host}:{args.port}')
    uvicorn.run(app, host=args.host, port=args.port)
