"""
Arabic Sign Language — Real-Time Inference (Desktop)
===================================================
Requirements:
    pip install opencv-python mediapipe tensorflow google-genai gtts numpy pygame arabic-reshaper python-bidi pillow

Usage:
    python asl_desktop.py --model arabic_asl_model.keras --class_map class_map.json
"""

import cv2
import numpy as np
import json, time, argparse, threading, os, io
from collections import deque
import pygame
import arabic_reshaper
from bidi.algorithm import get_display
from PIL import ImageFont, ImageDraw, Image

# Import shared logic
from asl_logic import SignLanguageProcessor

# ── Load .env manually (no dotenv dependency) ───────────────────────────────
_env_path = os.path.join(os.path.dirname(__file__), '.env')
if os.path.exists(_env_path):
    with open(_env_path) as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith('#') and '=' in _line:
                _k, _v = _line.split('=', 1)
                os.environ.setdefault(_k.strip(), _v.strip().strip('"\''))

# ── Args ──────────────────────────────────────────────────────────────────────
parser = argparse.ArgumentParser()
parser.add_argument('--model',      default='arabic_asl_model.keras')
parser.add_argument('--class_map',  default='class_map.json')
parser.add_argument('--landmarker', default='hand_landmarker.task')
parser.add_argument('--gemini_key', default=None)
parser.add_argument('--pause',      type=float, default=2.0)
parser.add_argument('--confidence', type=float, default=0.7)
parser.add_argument('--stable',      type=int,   default=8)
parser.add_argument('--min_letters', type=int,   default=2)
parser.add_argument('--rotate',      type=int,   default=0, choices=[0, -90, 90],
                    help='Rotate frame: 0=normal, 90=clockwise, -90=counter-clockwise')
parser.add_argument('--dictionary',  default='arabic_words.json',
                    help='Local Arabic word dictionary (JSON)')
parser.add_argument('--font',        default=None,
                    help='Path to Arabic TrueType font (auto-search if not set)')
args = parser.parse_args()

ROTATION_MAP = {0: None, 90: cv2.ROTATE_90_CLOCKWISE, -90: cv2.ROTATE_90_COUNTERCLOCKWISE}
rotate_op = ROTATION_MAP[args.rotate]

# ── Initialize Shared Logic ───────────────────────────────────────────────────
print('Initializing Sign Language Processor...')
gemini_key = args.gemini_key or os.environ.get('GEMINI_API_KEY')
processor = SignLanguageProcessor(
    model_path=args.model,
    class_map_path=args.class_map,
    landmarker_path=args.landmarker,
    dictionary_path=args.dictionary,
    gemini_key=gemini_key
)
print(f'Processor ready ✓ ({processor.num_classes} classes)')

def adaptive_pause(count):
    if count <= 1:
        return args.pause * 1.5
    elif count <= 3:
        return args.pause
    else:
        return args.pause * 0.6

# ── TTS ───────────────────────────────────────────────────────────────────────
pygame.mixer.init()

def speak_arabic(text):
    if not text or not text.strip():
        return
    try:
        from gtts import gTTS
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

# ── State ─────────────────────────────────────────────────────────────────────
letter_buffer   = []
word_history    = []
sentence_words  = []
sentence_text   = ''
stability_queue = deque(maxlen=args.stable)
last_added      = None
last_hand_time  = time.time()
gemini_pending  = False
gemini_result   = ''
gemini_running  = False

def run_pipeline_async(letters):
    global gemini_result, gemini_running, sentence_text, sentence_words
    gemini_running = True
    gemini_result  = 'Processing...'
    
    result = processor.process_buffer(letters)

    if result['arabic']:
        sentence_words.append(result['arabic'])
        sentence_text = ' '.join(sentence_words)
    
    gemini_result  = f"{result['arabic']}  ({result['english']})"
    word_history.append({'letters': list(letters), 'result': gemini_result})
    speak_arabic(sentence_text if sentence_text else result['arabic'])
    gemini_running = False

# ── OpenCV display helpers ────────────────────────────────────────────────────
FONT      = cv2.FONT_HERSHEY_SIMPLEX
GREEN     = (0, 200, 0)
YELLOW    = (0, 200, 220)
WHITE     = (255, 255, 255)
DARK_GRAY = (30, 30, 30)

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_ARABIC_FONT_PATHS = [
    args.font,
    os.path.join(_SCRIPT_DIR, 'NotoSansArabicUI-Regular.ttf'),
    os.path.join(_SCRIPT_DIR, 'fonts', 'NotoSansArabicUI-Regular.ttf'),
    '/usr/share/fonts/noto/NotoSansArabicUI-Regular.ttf',
    '/usr/share/fonts/opentype/noto/NotoSansArabicUI-Regular.ttf',
]
ARABIC_FONT = None
for _p in _ARABIC_FONT_PATHS:
    if _p and os.path.exists(_p):
        try:
            ARABIC_FONT = ImageFont.truetype(_p, 22)
            break
        except (OSError, IOError):
            continue
if ARABIC_FONT is None:
    print('WARNING: No Arabic font found — Arabic text will not render')

def draw_arabic_only(frame, text, pos, color=WHITE):
    if ARABIC_FONT is None:
        return
    x, y = pos
    temp = Image.new('RGB', (1, 1))
    temp_d = ImageDraw.Draw(temp)
    bbox = temp_d.textbbox((0, 0), text, font=ARABIC_FONT)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad = 3
    w, h = tw + pad * 2, th + pad * 2
    text_img = Image.new('RGB', (w, h), DARK_GRAY)
    text_draw = ImageDraw.Draw(text_img)
    text_draw.text((pad - bbox[0], pad - bbox[1]), text, font=ARABIC_FONT, fill=color)
    text_np = cv2.cvtColor(np.array(text_img), cv2.COLOR_RGB2BGR)
    x1 = max(0, min(x + bbox[0] - pad, frame.shape[1] - 1))
    y1 = max(0, min(y + bbox[1] - pad, frame.shape[0] - 1))
    x2 = min(x1 + w, frame.shape[1])
    y2 = min(y1 + h, frame.shape[0])
    frame[y1:y2, x1:x2] = text_np[:y2 - y1, :x2 - x1]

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

try:
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.flip(frame, 1)
        if rotate_op is not None:
            frame = cv2.rotate(frame, rotate_op)
        frame_h, frame_w = frame.shape[:2]
        img_rgb          = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        now              = time.time()

        vec, landmarks = processor.extract_landmarks(img_rgb)
        letter_name = None
        arabic_letter = None
        confidence = 0.0

        # ── Hand detected ─────────────────────────────────────────────────────────
        if vec is not None:
            last_hand_time = now
            gemini_pending = True

            letter_name, arabic_letter, confidence = processor.predict_letter(vec)
            draw_landmarks(frame, landmarks, frame_w, frame_h)

            if confidence >= args.confidence:
                stability_queue.append(letter_name)
                if (len(stability_queue) == args.stable
                        and len(set(stability_queue)) == 1
                        and stability_queue[0] != last_added):
                    letter_buffer.append(letter_name)
                    last_added = letter_name
                    stability_queue.clear()
            else:
                stability_queue.clear()
        # ── No hand ───────────────────────────────────────────────────────────────
        else:
            elapsed = now - last_hand_time

            if letter_buffer and gemini_pending and elapsed >= adaptive_pause(len(letter_buffer)) and not gemini_running and len(letter_buffer) >= args.min_letters:
                t = threading.Thread(target=run_pipeline_async, args=(list(letter_buffer),))
                t.start()
                letter_buffer.clear()
                last_added     = None
                gemini_pending = False

        # ── Draw UI ───────────────────────────────────────────────────────────────
        y = 25
        detected_str = arabic_letter if arabic_letter else '—'
        if any('\u0600' <= c <= '\u06FF' for c in detected_str):
            detected_str = arabic_reshaper.reshape(detected_str)
        cv2.putText(frame, 'Detected:', (5, y), FONT, 0.55, GREEN if arabic_letter else WHITE, 1)
        lw = cv2.getTextSize('Detected:', FONT, 0.55, 1)[0][0]
        draw_arabic_only(frame, detected_str, (10 + lw, y - 18),
                         color=GREEN if arabic_letter else WHITE)

        y += 22
        recognized_str = ' '.join(processor.to_arabic(l) for l in letter_buffer) if letter_buffer else '—'
        if any('\u0600' <= c <= '\u06FF' for c in recognized_str):
            recognized_str = arabic_reshaper.reshape(recognized_str)
        cv2.putText(frame, 'Recognized:', (5, y), FONT, 0.55, WHITE, 1)
        lw = cv2.getTextSize('Recognized:', FONT, 0.55, 1)[0][0]
        draw_arabic_only(frame, recognized_str, (10 + lw, y - 18), color=WHITE)

        y += 22
        sentence_display = sentence_text if sentence_text else '—'
        if any('\u0600' <= c <= '\u06FF' for c in sentence_display):
            sentence_display = arabic_reshaper.reshape(sentence_display)
        cv2.putText(frame, 'Sentence:', (5, y), FONT, 0.55, YELLOW, 1)
        lw = cv2.getTextSize('Sentence:', FONT, 0.55, 1)[0][0]
        draw_arabic_only(frame, sentence_display, (10 + lw, y - 18), color=YELLOW)

        cv2.putText(frame, 'Q:quit  C:clear  Space:commit', (5, frame_h - 10),
                    FONT, 0.4, WHITE, 1)

        cv2.imshow('Arabic ASL', frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('c'):
            letter_buffer.clear()
            stability_queue.clear()
            sentence_words.clear()
            sentence_text = ''
            last_added = None
            print('Buffer and sentence cleared')
        elif key == ord(' ') and letter_buffer and not gemini_running:
            t = threading.Thread(target=run_pipeline_async, args=(list(letter_buffer),))
            t.start()
            letter_buffer.clear()
            last_added = None
            gemini_pending = False
finally:
    cap.release()
    cv2.destroyAllWindows()
    processor.close()
    print('\nSession ended.')
    if sentence_text:
        print(f'\nFull sentence: {sentence_text}')
    if word_history:
        print('\nWords formed:')
        for entry in word_history:
            print(f"  {' '.join(entry['letters'])} → {entry['result']}")
