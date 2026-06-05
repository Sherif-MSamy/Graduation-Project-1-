"""
Arabic Sign Language — Real-Time Inference
==========================================
Requirements:
    pip install opencv-python mediapipe tensorflow google-genai gtts numpy

Usage:
    python inference.py --model arabic_asl_model.keras --class_map class_map.json

Controls:
    Q  — quit
    C  — clear letter buffer manually
"""

import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision
import numpy as np
import tensorflow as tf
from google import genai
from google.genai import types
from gtts import gTTS
import json, time, argparse, threading, os, io
from collections import deque
import pygame

# ── Args ──────────────────────────────────────────────────────────────────────
parser = argparse.ArgumentParser()
parser.add_argument('--model',      default='arabic_asl_model.keras')
parser.add_argument('--class_map',  default='class_map.json')
parser.add_argument('--landmarker', default='hand_landmarker.task')
parser.add_argument('--gemini_key', default=None)
parser.add_argument('--pause',      type=float, default=2.0)
parser.add_argument('--confidence', type=float, default=0.75)
parser.add_argument('--stable',     type=int,   default=12)
args = parser.parse_args()

# ── Letter map (local, no API needed) ────────────────────────────────────────
LETTER_MAP = {
    'alef': 'ا', 'ba': 'ب', 'ta': 'ت', 'tha': 'ث',
    'jeem': 'ج', 'ha': 'ح', 'kha': 'خ', 'dal': 'د',
    'thal': 'ذ', 'ra': 'ر', 'zay': 'ز', 'seen': 'س',
    'sheen': 'ش', 'sad': 'ص', 'dad': 'ض', 'tah': 'ط',
    'zah': 'ظ', 'ain': 'ع', 'ghain': 'غ', 'fa': 'ف',
    'qaf': 'ق', 'kaf': 'ك', 'lam': 'ل', 'meem': 'م',
    'noon': 'ن', 'ha2': 'ه', 'waw': 'و', 'ya': 'ي',
    'laa': 'لا', 'alef_maksura': 'ى', 'ta_marbuta': 'ة'
}

def letters_to_arabic(letters):
    return ''.join(LETTER_MAP.get(l.lower(), l) for l in letters)

# ── Load model & class map ────────────────────────────────────────────────────
print('Loading model...')
with open(args.class_map, encoding='utf-8') as f:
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
model.load_weights(args.model)
print(f'Model loaded ✓  ({num_classes} classes)')

# ── Gemini ────────────────────────────────────────────────────────────────────
api_key = 'AQ.Ab8RN6Ly1dj8Ft-Ricn4uo4kCFfbSok3FDXYgb8SKXBR6tow6w'
client  = genai.Client(api_key=api_key)
print('Gemini ready ✓')

def ask_gemini(arabic_str):
    if not arabic_str:
        return {"arabic": "", "english": ""}
    prompt = f"""Given these Arabic letters: {arabic_str}
Suggest the single most likely Arabic word. Account for repeated letters.
Reply in JSON only: {{"arabic": "...", "english": "..."}}"""
    try:
        response = client.models.generate_content(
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

# ── TTS ───────────────────────────────────────────────────────────────────────
pygame.mixer.init()

def speak_arabic(text):
    if not text or not text.strip():
        return
    try:
        tts = gTTS(text=text, lang='ar')
        buf = io.BytesIO()
        tts.write_to_fp(buf)
        buf.seek(0)
        audio_data = buf.read()
        if len(audio_data) < 100:
            return
        buf.seek(0)
        pygame.mixer.music.load(buf)
        pygame.mixer.music.play()
    except Exception as e:
        print(f'TTS error: {e}')

# ── MediaPipe ─────────────────────────────────────────────────────────────────
base_options = mp_python.BaseOptions(model_asset_path=args.landmarker)
options      = vision.HandLandmarkerOptions(
                   base_options=base_options,
                   num_hands=1,
                   min_hand_detection_confidence=0.6,
                   min_hand_presence_confidence=0.5,
                   min_tracking_confidence=0.5)
detector = vision.HandLandmarker.create_from_options(options)

def extract_landmarks(img_rgb):
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=img_rgb)
    result   = detector.detect(mp_image)
    if result.hand_landmarks:
        lm    = result.hand_landmarks[0]
        wrist = lm[0]
        vec   = []
        for pt in lm:
            vec.extend([pt.x - wrist.x, pt.y - wrist.y, pt.z - wrist.z])
        return np.array(vec, dtype=np.float32), result.hand_landmarks[0]
    return None, None

def predict_letter(vec):
    probs = np.array(model.predict(vec[np.newaxis], verbose=0)).flatten()
    idx   = int(np.argmax(probs))
    return class_map[str(idx)], float(probs[idx])

# ── State ─────────────────────────────────────────────────────────────────────
letter_buffer   = []
word_history    = []
stability_queue = deque(maxlen=args.stable)
last_added      = None
last_hand_time  = time.time()
gemini_pending  = False
gemini_result   = ''
gemini_running  = False

def run_pipeline_async(letters):
    global gemini_result, gemini_running
    gemini_running = True
    gemini_result  = 'Processing...'
    arabic_str     = letters_to_arabic(letters)
    result         = ask_gemini(arabic_str)
    gemini_result  = f"{result['arabic']}  ({result['english']})"
    word_history.append({'letters': list(letters), 'result': gemini_result})
    speak_arabic(result['arabic'])
    gemini_running = False

# ── OpenCV display helpers ────────────────────────────────────────────────────
FONT      = cv2.FONT_HERSHEY_SIMPLEX
GREEN     = (0, 200, 0)
RED       = (0, 0, 220)
YELLOW    = (0, 200, 220)
WHITE     = (255, 255, 255)
DARK_GRAY = (30, 30, 30)

def draw_text_box(frame, text, pos, font_scale=0.7, color=WHITE, bg=DARK_GRAY, thickness=2):
    x, y = pos
    (w, h), _ = cv2.getTextSize(text, FONT, font_scale, thickness)
    cv2.rectangle(frame, (x - 5, y - h - 8), (x + w + 5, y + 5), bg, -1)
    cv2.putText(frame, text, (x, y), FONT, font_scale, color, thickness)

def draw_landmarks(frame, landmarks, frame_w, frame_h):
    connections = [
        (0,1),(1,2),(2,3),(3,4),
        (0,5),(5,6),(6,7),(7,8),
        (0,9),(9,10),(10,11),(11,12),
        (0,13),(13,14),(14,15),(15,16),
        (0,17),(17,18),(18,19),(19,20),
        (5,9),(9,13),(13,17)
    ]
    pts = [(int(lm.x * frame_w), int(lm.y * frame_h)) for lm in landmarks]
    for a, b in connections:
        cv2.line(frame, pts[a], pts[b], GREEN, 2)
    for pt in pts:
        cv2.circle(frame, pt, 4, WHITE, -1)
        cv2.circle(frame, pt, 4, GREEN, 1)

# ── Main loop ─────────────────────────────────────────────────────────────────
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH,  640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

print('\nStarting... Press Q to quit, C to clear buffer.\n')

while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame            = cv2.flip(frame, 1)
    frame_h, frame_w = frame.shape[:2]
    img_rgb          = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    now              = time.time()

    vec, landmarks = extract_landmarks(img_rgb)

    # ── Hand detected ─────────────────────────────────────────────────────────
    if vec is not None:
        last_hand_time = now
        gemini_pending = True

        letter, confidence = predict_letter(vec)
        draw_landmarks(frame, landmarks, frame_w, frame_h)

        if confidence >= args.confidence:
            stability_queue.append(letter)
            if (len(stability_queue) == args.stable
                    and len(set(stability_queue)) == 1):
                letter_buffer.append(letter)
                last_added = letter
                stability_queue.clear()
            status_text  = f'Detected: {letter}  ({confidence*100:.1f}%)'
            status_color = GREEN
        else:
            stability_queue.clear()
            status_text  = f'Low confidence: {letter}  ({confidence*100:.1f}%)'
            status_color = YELLOW
    # ── No hand ───────────────────────────────────────────────────────────────
    else:
        elapsed   = now - last_hand_time
        remaining = max(0.0, args.pause - elapsed)

        if letter_buffer and gemini_pending and elapsed >= args.pause and not gemini_running:
            t = threading.Thread(target=run_pipeline_async, args=(list(letter_buffer),))
            t.start()
            letter_buffer.clear()
            stability_queue.clear()
            last_added     = None
            gemini_pending = False

        if remaining > 0 and letter_buffer:
            status_text  = f'Remove hand... processing in {remaining:.1f}s'
            status_color = YELLOW
        else:
            status_text  = 'No hand detected'
            status_color = RED

    # ── Draw UI ───────────────────────────────────────────────────────────────
    cv2.rectangle(frame, (0, 0), (frame_w, 50), DARK_GRAY, -1)
    cv2.putText(frame, 'Arabic Sign Language', (10, 33), FONT, 0.9, WHITE, 2)

    draw_text_box(frame, status_text, (10, 80), color=status_color)

    buffer_str = ' '.join(letter_buffer) if letter_buffer else '(empty)'
    draw_text_box(frame, f'Buffer: {buffer_str}', (10, 120), color=WHITE)

    y_offset = 160
    if gemini_running:
        draw_text_box(frame, 'Processing...', (10, y_offset), color=YELLOW)
    elif word_history:
        draw_text_box(frame, f"Word: {word_history[-1]['result']}", (10, y_offset), color=GREEN)

    draw_text_box(frame, 'Q: quit   C: clear buffer', (10, frame_h - 15),
                  font_scale=0.55, color=WHITE, bg=DARK_GRAY)

    cv2.imshow('Arabic ASL', frame)

    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'):
        break
    elif key == ord('c'):
        letter_buffer.clear()
        stability_queue.clear()
        last_added = None
        print('Buffer cleared')

cap.release()
cv2.destroyAllWindows()
detector.close()
print('\nSession ended.')
if word_history:
    print('\nWords formed:')
    for entry in word_history:
        print(f"  {' '.join(entry['letters'])} → {entry['result']}")
