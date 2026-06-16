import os
import json
import io
import numpy as np
import tensorflow as tf
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision
from google import genai
from google.genai import types
from gtts import gTTS

class SignLanguageProcessor:
    LETTER_MAP = {
        'ain': 'ع', 'al': 'ا', 'alef': 'ا', 'beh': 'ب',
        'dad': 'ض', 'dal': 'د', 'feh': 'ف', 'ghain': 'غ',
        'hah': 'ح', 'heh': 'ه', 'jeem': 'ج', 'kaf': 'ك',
        'khah': 'خ', 'laa': 'لا', 'lam': 'ل', 'meem': 'م',
        'noon': 'ن', 'qaf': 'ق', 'reh': 'ر', 'sad': 'ص',
        'seen': 'س', 'sheen': 'ش', 'tah': 'ط', 'teh': 'ت',
        'teh_marbuta': 'ة', 'thal': 'ذ', 'theh': 'ث',
        'waw': 'و', 'yeh': 'ي', 'zah': 'ظ', 'zain': 'ز'
    }
    
    _ALEF_TABLE = str.maketrans('أإآ', 'ااا')

    def __init__(self, model_path, class_map_path, landmarker_path, dictionary_path=None, gemini_key=None):
        self.model_path = model_path
        self.class_map_path = class_map_path
        self.landmarker_path = landmarker_path
        
        # Load class map
        with open(class_map_path, encoding='utf-8') as f:
            self.class_map = json.load(f)
        self.num_classes = len(self.class_map)
        
        # Build and load model
        self.model = self._build_model()
        self.model.load_weights(model_path)
        
        # Load landmarker
        base_options = mp_python.BaseOptions(model_asset_path=landmarker_path)
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            num_hands=1,
            min_hand_detection_confidence=0.6,
            min_hand_presence_confidence=0.5,
            min_tracking_confidence=0.5)
        self.detector = vision.HandLandmarker.create_from_options(options)
        
        # Dictionary
        self.word_trie = None
        if dictionary_path:
            self.word_trie = WordTrie(dictionary_path)
            
        # Gemini
        self.gemini_client = None
        if gemini_key:
            self.gemini_client = genai.Client(api_key=gemini_key)

    def _build_model(self):
        model = tf.keras.Sequential([
            tf.keras.layers.Input(shape=(63,)),
            tf.keras.layers.BatchNormalization(),
            tf.keras.layers.Dense(256, activation='relu'),
            tf.keras.layers.Dropout(0.4),
            tf.keras.layers.Dense(128, activation='relu'),
            tf.keras.layers.Dropout(0.3),
            tf.keras.layers.Dense(64,  activation='relu'),
            tf.keras.layers.Dropout(0.2),
            tf.keras.layers.Dense(self.num_classes, activation='softmax'),
        ])
        model.build((None, 63))
        return model

    @staticmethod
    def norm(s):
        return s.translate(SignLanguageProcessor._ALEF_TABLE)

    def letters_to_arabic(self, letters):
        return ''.join(self.LETTER_MAP.get(l.lower(), l) for l in letters)

    def to_arabic(self, class_name):
        return self.LETTER_MAP.get(class_name.lower(), class_name)

    def extract_landmarks(self, img_rgb):
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=img_rgb)
        result = self.detector.detect(mp_image)
        if result.hand_landmarks:
            lm = result.hand_landmarks[0]
            wrist = lm[0]
            vec = []
            for pt in lm:
                vec.extend([pt.x - wrist.x, pt.y - wrist.y, pt.z - wrist.z])
            return np.array(vec, dtype=np.float32), result.hand_landmarks[0]
        return None, None

    def predict_letter(self, vec):
        probs = np.array(self.model.predict(vec[np.newaxis], verbose=0)).flatten()
        idx = int(np.argmax(probs))
        class_name = self.class_map[str(idx)]
        return class_name, self.to_arabic(class_name), float(probs[idx])

    def ask_gemini(self, arabic_str, model_name='gemini-2.5-flash'):
        if not arabic_str or not self.gemini_client:
            return {"arabic": arabic_str, "english": ""}
        prompt = f"""Given these Arabic letters: {arabic_str}
Suggest the single most likely intended Arabic word.
- The letters may contain recognition errors (letter substitutions or repeats).
- Suggest the closest real Arabic word even if letters don't match exactly."""
        try:
            response = self.gemini_client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.1,
                    max_output_tokens=1000,
                    response_mime_type="application/json",
                    response_schema={"type": "OBJECT", "properties": {"arabic": {"type": "STRING"}, "english": {"type": "STRING"}}}
                )
            )
            if not response or not response.text:
                return {"arabic": arabic_str, "english": ""}
            raw = response.text.strip()
            return json.loads(raw)
        except Exception as e:
            print(f"Gemini API Error: {e}")
            return {"arabic": arabic_str, "english": ""}

    def process_buffer(self, letters, gemini_model='gemini-2.5-flash'):
        arabic_str = self.letters_to_arabic(letters)
        result = None
        if self.word_trie:
            result = self.word_trie.search(arabic_str)
        if not result and self.gemini_client and gemini_model != 'disabled':
            result = self.ask_gemini(arabic_str, model_name=gemini_model)
        if not result:
            result = {"arabic": arabic_str, "english": ""}
        return result

    def close(self):
        self.detector.close()

def speak_arabic_bytes(text):
    if not text or not text.strip():
        return None
    try:
        tts = gTTS(text=text, lang='ar')
        buf = io.BytesIO()
        tts.write_to_fp(buf)
        buf.seek(0)
        return buf.read()
    except Exception:
        return None

class WordTrie:
    def __init__(self, path):
        self.words = {}
        self._norm_words = {}
        if os.path.exists(path):
            with open(path, encoding='utf-8') as f:
                raw = json.load(f)
                for arabic, english in raw.items():
                    self.words[arabic] = english
                    self._norm_words.setdefault(SignLanguageProcessor.norm(arabic), arabic)
    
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
        if not letters_str: return None
        n = SignLanguageProcessor.norm(letters_str)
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
