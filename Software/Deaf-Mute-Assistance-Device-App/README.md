# Deaf Mute Assistance Device

**v0.5.2** — Built with Expo SDK 54 + Raspberry Pi Zero 2W

A full-duplex assistive system that **transcribes speech in real-time**, **translates sign language to text**, and **streams output to smart glasses** over BLE — with privacy-focused on-device AI or cloud-backed processing.

---

## Screenshots

| | Light | Dark |
|---|---|---|
| **Home** | ![Home Light](Screenshots/wteMain.jpeg) | ![Home Dark](Screenshots/blkMain.jpeg) |
| **Settings** | ![Settings Light](Screenshots/wteSettings.jpeg) | ![Settings Dark](Screenshots/blkSettings.jpeg) |
| **Transcription** | ![Transcript Light](Screenshots/wteTranscription.jpeg) | ![Transcript Dark](Screenshots/blkTranscription.jpeg) |
| **User Guide (EN)** | ![Guide EN Light](Screenshots/wteUserGuideEn.jpeg) | ![Guide EN Dark](Screenshots/blkUserGuideEn.jpeg) |

---

## What It Is

A **React Native + Raspberry Pi** hybrid system that bridges the deaf and mute community with the speaking world through:

- **Speech-to-text** via on-device Whisper (local, private) or remote WebSocket (cloud)
- **Sign language-to-text-and-speech** via MediaPipe + TensorFlow + Gemini
- **BLE streaming** of all text to smart glasses or an OLED display
- **Noise-cancelling microphone array** with direction-of-arrival and beamforming on a Pi Zero 2W

---

## Highlights & Features

### On-Device Intelligence
- **Whisper.cpp** via `whisper.rn` — Tiny / Base / Small models, English-only or Multilingual
- Fully offline inference — no internet required
- **4 quantization levels**: Standard, Q5, Q8 for size/accuracy trade-off
- Model downloads from HuggingFace with pause/resume/cancel and background notifications

### Smart Glasses Connectivity (BLE)
- **Bluetooth Low Energy** via `react-native-ble-plx` (HM-10 serial profile: UUID `ffe0`/`ffe1`)
- Transcriptions stream live to any BLE-compatible display
- **Remote commands**: `cmd:brightness:X`, `cmd:font:X`, `cmd:clear` sent over BLE
- Raspberry Pi **OLED BLE server** (Python / `bless`) drives SSD1306 0.96" display with Arabic text support

### Processing Modes
- **English** and **Arabic** transcription + Text-to-Speech (`expo-speech`)
- **Local Engine**: Runs entirely offline via `whisper.rn` — audio never leaves the device
- **Cloud Bridge**: Streams PCM16 audio over WebSocket to a remote server
- **Connection types**: Cloud API (WSS) or Local IP (WS) with live verification

### Hands-Free & UX
- **Silence detection** auto-finalizes sentences after 1s of inactivity
- **Audio sensitivity slider** adjusts VAD thresholds live
- **Dark/Light theme** — system-aware with manual override, 27-color token palette
- **Force Speaker** — Android native module routes TTS to built-in speaker, bypasses A2DP

### Audio Capture Modes

| Source | Hardware | Pipeline |
|--------|----------|----------|
| **Internal Mic** | Phone microphone | Direct input to Whisper / WebSocket |
| **Pi Mic Array** | 2 x INMP441 (I2S stereo) | DOA -> Beamforming -> Wiener/MMSE-LSA noise reduction -> WebSocket -> Phone |

### Sign Language Recognition
- Real-time hand tracking via **MediaPipe Hand Landmarker**
- Letter prediction via **TensorFlow Keras model** (trained on 35+ signs)
- **Gemini LLM** word suggestion from accumulated letter buffer
- Camera feed via **Pi Camera** MJPEG stream viewed in WebView
- TTS via server-generated MP3 audio played through `expo-av` + Force Speaker

### Visual Feedback
- Chat-style transcript with partial text spinner, finalized as solid bubble
- Audio equalizer bars for the Pi microphone array
- ASL camera overlay showing recognized letter, confidence, word chips, and sentence
- BLE connection status indicator on every screen

---

## Architecture Overview

```
┌──────────────────────────────────────────────────────────────────┐
│                    MOBILE APP (Expo / RN)                        │
│                                                                  │
│  ┌──────────────┐  ┌──────────┐  ┌──────────────┐               │
│  │ Home Screen  │  │ Settings │  │ Transcription │               │
│  │  (index.tsx) │  │(settings)│  │ (transcript)  │               │
│  └──────┬───────┘  └────┬─────┘  └──────┬───────┘               │
│         │               │               │                        │
│  ┌──────┴───────────────┴───────────────┴──────────────────┐     │
│  │              Context Provider Layer                      │     │
│  │   Theme ──► Download ──► Bluetooth ──► AudioSource      │     │
│  │                                │          │              │     │
│  │                         sendData    PCM16 audio          │     │
│  └──────────────────────────────────────────────────────────┘     │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐    │
│  │  ASL Screen (asl.tsx) ──► ASL Server (WS + MJPEG)       │    │
│  └──────────────────────────────────────────────────────────┘    │
└──────────────────────────┬───────────────────────────────────────┘
                           │
          ┌────────────────┼───────────────┐
          ▼                ▼              ▼
┌─────────────────┐ ┌──────────┐ ┌──────────────────┐
│  BLE Glasses    │ │ Cloud WS │ │  Pi Zero 2W      │
│  (OLED / LCD)   │ │ Server   │ │  (local network) │
└─────────────────┘ └──────────┘ └──────┬───────────┘
                                        │
                    ┌───────────────────┼──────────────┐
                    ▼                   ▼              ▼
          ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
          │ OLED/BLE     │  │ MIC Array    │  │ ASL Server   │
          │ Display      │  │ Audio WS     │  │ + PiCam      │
          │ (OLED.py)    │  │ (main.py)    │  │ (asl_server) │
          └──────────────┘  └──────────────┘  └──────────────┘
```

### Mobile App Structure

**5 screens** using expo-router file-based routing:

| Screen | File | Purpose |
|--------|------|---------|
| **Home** | `app/index.tsx` | Dashboard: engine selection, BLE status, navigation |
| **Settings** | `app/settings.tsx` | BLE config, model downloads, display control, theme, language |
| **Transcription** | `app/transcription.tsx` | Live recording, real-time transcript, TTS, silence detection |
| **Sign Language** | `app/asl.tsx` | ASL prediction server, camera view, Gemini word suggestions |
| **User Guide** | `app/user_guide.tsx` | Bilingual help (English / Arabic) |

#### Core Context Providers

```typescript
// app/_layout.tsx — Provider hierarchy wrapping all screens
export default function Layout() {
  return (
    <ThemeProvider>
      <DownloadProvider>
        <BluetoothProvider>
          <AudioSourceProvider>
            <Stack screenOptions={{ headerShown: false, animation: "fade" }} />
          </AudioSourceProvider>
        </BluetoothProvider>
      </DownloadProvider>
    </ThemeProvider>
  );
}
```

```typescript
// context/BluetoothContext.tsx — BLE connectivity (HM-10 serial profile)
const SERVICE_UUID = '0000ffe0-0000-1000-8000-00805f9b34fb';
const CHARACTERISTIC_UUID = '0000ffe1-0000-1000-8000-00805f9b34fb';

interface BluetoothContextType {
  isScanning: boolean;
  devices: Device[];
  connectedDevice: Device | null;
  scanDevices: () => Promise<void>;
  connectToDevice: (device: Device) => Promise<Device | null>;
  disconnect: () => Promise<void>;
  sendData: (data: string) => Promise<void>;  // UTF-8 text sent to glasses
}
```

```typescript
// context/AudioSourceContext.tsx — Publisher/subscriber audio pipeline
type MicSource = 'internal' | 'pi_ws';
type PiWsStatus = 'disconnected' | 'connecting' | 'connected' | 'failed';
type AudioDataCallback = (pcm: Int16Array) => void;

interface AudioSourceContextType {
  micSource: MicSource;
  piWsStatus: PiWsStatus;
  piWsUrl: string;
  setMicSource: (source: MicSource) => Promise<void>;
  setPiWsUrl: (url: string) => Promise<void>;
  connectPiWs: () => Promise<void>;
  disconnectPiWs: () => Promise<void>;
  onAudioData: (cb: AudioDataCallback) => () => void;  // subscribe to PCM16 chunks
}
```

The provider amplifies quiet audio (2.5x gain with Int16 clamping) and falls back to the internal mic when the Pi WebSocket disconnects.

#### Transcription Engine

```typescript
// app/transcription.tsx — Whisper realtime transcription
const { initWhisper, RealtimeTranscriber } = WhisperRN;

// Four recording modes (detected at runtime):
// 1. Remote (Cloud) — WebSocket PCM16 -> JSON partial/final messages
// 2. Local + Pi mic — Accumulate PCM16 -> transcribe WAV chunks
// 3. Local + RealtimeTranscriber — VAD-enabled realtime transcription
// 4. Local + transcribeRealtime — Fallback legacy realtime
```

#### ASL WebSocket Protocol (Typed)

```typescript
// app/asl.tsx — WebSocket message types from the ASL prediction server
type Prediction = {
  type: 'prediction';
  letter: string;       // Recognized letter
  letter_en: string;    // English transliteration
  confidence: number;
};

type WordSuggestion = {
  type: 'word_suggestion';
  letters: string[];
  arabic: string;       // Suggested word in Arabic
  english: string;      // English translation
  audio_base64?: string;  // gTTS MP3 for playback
};

type NoHand = { type: 'no_hand'; elapsed: number; remaining: number };
type SentenceUpdated = { type: 'sentence_updated'; sentence: string[] };
type BufferCleared = { type: 'buffer_cleared' };
```

### Raspberry Pi / Embedded Subsystems

The Pi Zero 2W runs **4 concurrent Python services** managed by a unified launcher:

```python
# Software/pipeline.py — Unified Pi launcher
SERVICES = {
    "OLED":  {"path": "OLED/OLED.py",           "desc": "BLE display server"},
    "MICs":  {"path": "NoiseCancelling/.../main.py", "desc": "Audio pipeline + WS stream"},
    "ASL":   {"path": "ASL-Server/asl_server.py","desc": "ASL prediction on :8001"},
    "PiCam": {"path": "ASL-Server/pi_cam_client.py","desc": "Camera -> ASL + MJPEG :5000"},
}
```

**Audio Pipeline** (`NoiseCancelling/Reducer-Connector/`):
```
2x INMP441 (I2S stereo)
  -> sounddevice capture
  -> SRP-PHAT Direction-of-Arrival
  -> Delay-and-Sum Beamformer
  -> Wiener Filter / MMSE-LSA Noise Reducer
  -> WebSocket streamer (PCM16 mono 16 kHz)
```

**BLE OLED Server** (`OLED/OLED.py`):
```python
# BLE GATT server for SSD1306 0.96" OLED (bless + luma)
class BLEOLEDServer:
    SERVICE_UUID = "0000ffe0-0000-1000-8000-00805f9b34fb"
    CHARACTERISTIC_UUID = "0000ffe1-0000-1000-8000-00805f9b34fb"

    def __init__(self):
        serial = i2c(port=1, address=0x3C)
        self.device = ssd1306(serial)
        self.width = 128
        self.height = 64

    # Handles: cmd:clear, cmd:font:X, cmd:brightness:X
    # Arabic text via arabic_reshaper + python-bidi (or Pillow raqm)
```

---

## Getting Started

### Prerequisites

- **Node.js** 20+ and **Bun** (or npm/yarn)
- **Android/iOS device** for testing (BLE requires physical hardware)
- **Raspberry Pi Zero 2W** (optional, for mic array + OLED + ASL)

### Quick Start

```bash
# 1. Clone and install
git clone https://github.com/ahmed5emad/Deaf-Mute-Assistance-Device.git
cd Deaf-Mute-Assistance-Device/Software/Deaf-Mute-Assistance-Device-App
bun install

# 2. Run the mobile app
npx expo run:android    # or: run:ios

# 3. (Optional) On your Pi, start all subsystems
cd Software
python3 pipeline.py
```

---

## How to Use It

### 1. Download Whisper Models
1. Go to **Settings > MODELS**
2. Choose **family** (Tiny / Base / Small), **language** (English / Multilingual), **quantization** (Standard / Q5 / Q8)
3. Tap **Download** — the app fetches ggml models from HuggingFace with live progress bars
4. Pause/resume/cancel anytime; downloads continue in the background via Android notifications

### 2. Start Transcription
1. On **Home**, toggle **Cloud Processing** OFF for local or ON for remote
2. Select a downloaded model (local) or enter a WebSocket URL + tap **Check** (remote)
3. Tap **Start Transcription** to enter the live recording interface

### 3. Connect Smart Glasses (BLE)
1. On **Home**, tap **Search** to scan for BLE devices (10-second timeout)
2. Select your receiver (smart glasses, Linux OLED, or HM-10 module)
3. Once connected, all transcriptions stream automatically to the device
4. In **Settings > DISPLAY CONTROL**, adjust brightness and font size over BLE

### 4. Recording & Playback
- **Waveform button** (center): turns red when actively listening
- **Record/Stop** (right): starts and stops the audio pipeline
- **Clear** (left): wipes the transcript and sends `cmd:clear` to connected glasses
- **Speaker icon** on any finalized message: reads it aloud via `expo-speech`
- Partial sentences show a spinner; finalized sentences become solid text bubbles
- Silence detection auto-finalizes after 1 second of quiet

### 5. Sign Language Recognition
1. On **Home**, tap **Sign Language** to enter the ASL screen
2. Configure the ASL server IP:port (default `:8001`) and camera stream IP:port
3. Select a **Gemini model** for word prediction (2.5 Flash / 2.0 Flash / 1.5 Flash / Disabled)
4. Tap **Start Stream** to see the camera feed with live prediction overlay
5. Recognized letters accumulate as chips; Gemini suggests full words
6. Tap **Speak** to hear the sentence via server-generated TTS

---

## Model Configuration Guide

### Whisper Size Recommendations

| Model | Size  | RAM     | Speed    | Accuracy |
|-------|-------|---------|----------|----------|
| Tiny  | 75 MB | Low     | Fastest  | Basic    |
| Base  | 145MB | Medium  | Fast     | Good     |
| Small | 480MB | High    | Moderate | Best     |

### Quantization Options

| Type         | Description |
|--------------|-------------|
| **Standard** (Q4_0) | Default — balanced size and speed |
| **Q5**       | Higher accuracy, slightly larger |
| **Q8**       | Near-lossless, largest file |
| **Multilingual** | Required for non-English languages |

---

## WebSocket API Reference

### Audio Transcription Protocol (Cloud Bridge)

**Connection:** `ws://<host>:<port>` or `wss://<host>/path`

**Client -> Server:** Raw PCM16 mono 16 kHz audio chunks (binary frames)

**Server -> Client:** JSON messages:
```json
{"type": "partial", "text": "..."}          // In-progress transcription
{"type": "final", "text": "..."}            // Finalized sentence
{"type": "download_start", "size": 12345}
{"type": "download_progress", "downloaded": 6000, "total": 12345}
{"type": "download_complete"}
{"type": "switching_model"}
{"type": "switched_model", "model": "base"}
{"type": "error", "message": "..."}
```

### ASL Prediction Protocol

**Connection:** `ws://<server_ip>:8001/ws/events`

**Server -> Client:** JSON messages:
```json
{"type": "prediction", "letter": "alif", "letter_en": "alif", "confidence": 0.95}
{"type": "word_suggestion", "letters": ["a", "n"], "arabic": "...", "english": "that", "audio_base64": "..."}
{"type": "no_hand", "elapsed": 2.5, "remaining": 0.5, "buffer_size": 3}
{"type": "sentence_updated", "sentence": ["I am", "fine"]}
```

**Client -> Server:**
```json
{"cmd": "clear"}
{"cmd": "speak", "text": "I am fine"}
```

---

## Supported Hardware & BLE Devices

### Smart Glasses / Display Receivers
- Any BLE device with HM-10 serial profile (UUID `ffe0`/`ffe1`)
- Raspberry Pi + SSD1306 OLED — Python BLE server included (`OLED/OLED.py`)
- Custom Linux receiver using `bless`, Tkinter, or `blessed` terminal

### Pi Zero 2W Subsystems

| Component | Purpose |
|-----------|---------|
| **2 x INMP441** I2S mic array | Audio capture with DOA + beamforming |
| **SSD1306 0.96" OLED** | BLE-connected text display |
| **Pi Camera** | MJPEG stream for ASL hand tracking |
| **Speaker** | TTS audio output from ASL server |

### Cloud Bridge Server
Any server that accepts WebSocket binary PCM16 audio and returns the JSON protocol above can act as a remote transcription backend.

---

## License

This project is open-source and available under the [MIT License](LICENSE).
