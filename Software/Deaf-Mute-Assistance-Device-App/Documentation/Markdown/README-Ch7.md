# Chapter 7: The Backend Servers

### *A Python FastAPI Sign Language Server and a Bun/TypeScript Speech Transcription Server*

---

## 7.1 Introduction

The mobile app described in Chapter 6 depends on two backend servers to deliver its core functionality — speech-to-text transcription and sign language recognition. Neither task can be performed entirely on-device: the Whisper speech models are multiple gigabytes and require GPU acceleration, while the Arabic sign language classifier needs a trained neural network, a MediaPipe hand landmark detector, and an optional LLM for word suggestion.

This chapter covers both servers in detail:

1. **ASR Server** — A Bun/TypeScript server that wraps `whisper.cpp` via native Node.js bindings. It accepts real-time PCM16 audio over WebSocket and returns partial/final transcriptions.
2. **ASL Server** — A Python FastAPI server that receives base64-encoded camera frames over WebSocket, extracts hand landmarks via MediaPipe, classifies Arabic sign language letters via a Keras neural network, suggests words via Google Gemini, and produces spoken Arabic audio via gTTS.

Both servers are designed for deployment on a local network (or the same Raspberry Pi), communicating with the mobile app over WebSocket.

```mermaid
flowchart TD
    subgraph Mobile["Mobile App (Chapter 6)"]
        TS["Transcription Screen"]
        AS["ASL Screen (MJPEG WebView)"]
        SH["Settings / Home (model mgmt, BLE)"]
    end

    subgraph ASR["ASR Server (Bun / TypeScript) — Port 3000"]
        Whisper["Whisper (whisper.cpp / CUDA)<br/>ggml models 1.6–2.9 GB"]
    end

    subgraph ASL["ASL Server (Python / FastAPI) — Port 8001"]
        MP["MediaPipe Hand Landmarker<br/>21 landmarks × 3 = 63 features"]
        KNN["Keras NN<br/>(31 classes, 59K params)"]
        SB["Stability Buffer<br/>(8 frames)"]
        GM["Gemini 2.5 Flash<br/>(word suggestion)"]
        TTS["gTTS → Arabic Speech"]
        PC["Pi Camera Client<br/>MJPEG stream :5000"]
        REST["REST Endpoints<br/>POST /clear, POST /speak"]
        MP --> KNN --> SB --> GM --> TTS
        REST --- SB
    end

    WebClient["Web Client (ngrok HTML)"]

    TS -->|"PCM16 audio / WebSocket"| ASR
    AS -->|"base64 JPEG / WebSocket"| ASL
    AS -->|"HTTP MJPEG / video preview"| PC
    WebClient -->|"WebSocket"| ASR
```

### 7.1.1 Why Two Servers?

Speech recognition and sign language recognition have fundamentally different requirements:

| Dimension | ASR Server | ASL Server |
|-----------|-----------|------------|
| Language | Bun/TypeScript | Python |
| ML Runtime | whisper.cpp (C++ via N-API) | TensorFlow/Keras + MediaPipe |
| Hardware | GPU (CUDA) preferred | CPU-only inference |
| Audio/Video | PCM16 audio over WebSocket | JPEG frames over WebSocket |
| Model size | 1.6–2.9 GB (ggml) | 744 KB (Keras weights) + 7.5 MB (MediaPipe) |
| LLM integration | None | Google Gemini (optional) |
| TTS output | None | gTTS (Arabic speech) |

The ASR server is GPU-bound and benefits from CUDA acceleration for low-latency transcription. The ASL server is CPU-bound and lightweight enough to run on a Raspberry Pi alongside the camera interface.

### 7.1.2 Chapter Structure

Section 7.2 covers the ASR server (three TypeScript source files totaling 254 lines). Section 7.3 covers the ASL server (three Python source files totaling 926 lines, plus config files). Section 7.4 covers deployment considerations.

---

## 7.2 ASR Server — Real-Time Speech Transcription

The ASR server lives in `Servers/Asr/`. It is a minimal, single-purpose WebSocket server that receives raw PCM16 mono 16 kHz audio from the mobile app and streams back partial and final transcriptions using OpenAI's Whisper model.

### 7.2.1 Technology Stack

**Runtime.** The server uses [Bun](https://bun.sh) v1.3.9, an all-in-one JavaScript runtime that bundles a fast HTTP/WebSocket server, a package manager, and a test runner. Bun was chosen over Node.js for its built-in WebSocket support (no `ws` library needed) and its hot-reload mode (`--hot`), which restarts the server on file changes during development.

**Whisper bindings.** The critical dependency is `@fugood/whisper.node` v1.0.16, which provides native Node.js bindings for [whisper.cpp](https://github.com/ggerganov/whisper.cpp). These bindings load quantized ggml model files and expose a `transcribeData()` method that accepts raw PCM16 audio and returns transcribed text. Two platform-specific native modules are included:

- `@fugood/node-whisper-linux-x64-cuda` — CUDA-accelerated for NVIDIA GPUs
- `@fugood/node-whisper-linux-x64` — CPU fallback

The server enables GPU mode by default (`useGpu: true`, `useFlashAttn: true`), yielding typical processing times of 0.05–0.3 seconds for 1.5 seconds of audio on an RTX 3060 Laptop GPU.

**Why not Python?** Python alternatives exist (e.g., `whisper-openvino`, `faster-whisper`), but Bun's built-in WebSocket server eliminates the need for a separate ASGI server (uvicorn/gunicorn) and the `@fugood/whisper.node` bindings provide direct whisper.cpp access with minimal overhead.

### 7.2.2 Server Entry Point (`server/src/index.ts`)

The main server file is 127 lines. It does three things:

1. Creates a singleton `Transcriber` instance
2. Auto-loads a default Whisper model on startup
3. Runs Bun's built-in HTTP + WebSocket server on port 3000

**Startup and model initialization:**

```typescript
import { serve } from "bun";
import { Transcriber } from "./transcriber";
import { AVAILABLE_MODELS, isModelDownloaded, downloadModel,
         listLocalModels, type WhisperModel } from "./models";

const transcriber = new Transcriber();

if (isModelDownloaded("Arabic-1")) {
  await transcriber.init("Arabic-1");
} else if (isModelDownloaded("Arabic-2")) {
  await transcriber.init("Arabic-2");
}
```

The server prefers the fine-tuned "Arabic" models (custom-trained for Arabic/English code-switching) and falls back to the stock Whisper `large-v3` or `small` models. If no model is found, the server starts with a null transcriber — the client must trigger a model download via WebSocket before transcribing.

**WebSocket server with per-connection state:**

```typescript
type WSData = {
  audioBuffer: Int16Array;
  isTranscribing: boolean;
  language: string;
};

const server = serve<WSData>({
  port: 3000,
  fetch(req, server) {
    if (server.upgrade(req, {
      data: {
        audioBuffer: new Int16Array(0),
        isTranscribing: false,
        language: "en"
      }
    })) {
      return undefined;
    }
    return new Response("Whisper Server Running", { status: 200 });
  },
```

Each WebSocket connection carries its own `WSData` state — a rolling audio buffer, a transcription-in-progress flag, and a language setting. This design keeps the server stateless with respect to connections: no global arrays or mutexes are needed. The `serve` generic `serve<WSData>` ensures that `ws.data` is typed correctly throughout the handler.

**WebSocket message handler:**

```typescript
  websocket: {
    open(ws) {
      ws.send(JSON.stringify({
        type: "models",
        available: AVAILABLE_MODELS,
        downloaded: listLocalModels()
      }));
    },
    async message(ws, message) {
      const data = ws.data;

      if (typeof message === "string") {
        const payload = JSON.parse(message);
        if (payload.type === "reset") {
          data.audioBuffer = new Int16Array(0);
          ws.send(JSON.stringify({ type: "reset" }));
        }
        else if (payload.type === "set_language") {
          data.language = payload.language || "en";
        }
        else if (payload.type === "download_model") {
          const model = payload.model as WhisperModel;
          ws.send(JSON.stringify({ type: "download_start", model }));
          await downloadModel(model, (progress) => {
            ws.send(JSON.stringify({ type: "download_progress", model, progress }));
          });
          ws.send(JSON.stringify({ type: "download_complete", model,
            downloaded: listLocalModels() }));
        }
        else if (payload.type === "switch_model") {
          const model = payload.model as WhisperModel;
          if (!isModelDownloaded(model)) {
            ws.send(JSON.stringify({ type: "error",
              message: "Model not downloaded" }));
            return;
          }
          ws.send(JSON.stringify({ type: "switching_model", model }));
          await transcriber.init(model);
          ws.send(JSON.stringify({ type: "switched_model", model }));
        }
        return;
      }
```

The handler branches on message type: string messages are JSON commands (model management, language switching, buffer reset), while binary messages are raw PCM16 audio chunks. The separation is deliberate — control messages must be processed before audio data to avoid race conditions (e.g., switching language mid-transcription).

**Binary audio processing pipeline:**

```typescript
      const chunk = new Int16Array(message.buffer, message.byteOffset,
                                   message.byteLength / 2);
      const newBuffer = new Int16Array(data.audioBuffer.length + chunk.length);
      newBuffer.set(data.audioBuffer);
      newBuffer.set(chunk, data.audioBuffer.length);
      data.audioBuffer = newBuffer;

      const MAX_SAMPLES = 16000 * 60;
      if (data.audioBuffer.length > MAX_SAMPLES) {
        data.audioBuffer = data.audioBuffer.slice(-MAX_SAMPLES);
      }

      if (!data.isTranscribing && data.audioBuffer.length >= 16000 * 1.5) {
        data.isTranscribing = true;
        try {
          const currentBuffer = data.audioBuffer.slice();
          const result = await transcriber.transcribe(
            currentBuffer.buffer, data.language, (text) => {
              ws.send(JSON.stringify({ type: "partial", text }));
            });
          ws.send(JSON.stringify({ type: "final", text: result.result }));
        } finally {
          data.isTranscribing = false;
        }
      }
```

**Audio buffer design choices:**

1. **Rolling 60-second window** (`MAX_SAMPLES = 16000 * 60`). In 16 kHz mono audio, 60 seconds produces 960,000 Int16 samples, or 1.92 MB per connection. This is a reasonable memory budget for a few simultaneous clients. The window is needed because Whisper uses context from earlier audio to improve accuracy — but keeping everything would cause unbounded growth.

2. **1.5-second trigger threshold** (24000 samples). This balances latency against accuracy. A shorter trigger (e.g., 0.5 s) would produce faster initial results but Whisper would have less acoustic context, reducing accuracy. The 1.5 s threshold was chosen empirically: it captures short phrases like single words while keeping end-to-end latency under 2 seconds.

3. **`isTranscribing` lock**. The flag prevents overlapping transcriptions. If the previous transcription takes longer than the audio accumulation (possible on CPU or with large models), the server skips intermediate chunks rather than queuing them. This is deliberate — real-time transcription should favor low latency over completeness.

4. **Buffer snapshot (`currentBuffer = data.audioBuffer.slice()`)**. The transcription runs asynchronously. Without the snapshot, new audio arriving during transcription would shift the buffer under the running Whisper process, producing garbled results.

### 7.2.3 The Transcriber Class (`server/src/transcriber.ts`)

The `Transcriber` class wraps `@fugood/whisper.node`'s `initWhisper()` function:

```typescript
import { initWhisper, type WhisperContext } from "@fugood/whisper.node";
import { getModelPath, type WhisperModel } from "./models";

export class Transcriber {
  private context: WhisperContext | null = null;
  private currentModel: WhisperModel | null = null;

  async init(model: WhisperModel = "Arabic-1") {
    if (this.currentModel === model && this.context) return;

    if (this.context) {
      await this.context.release();
    }

    const modelPath = getModelPath(model);
    this.context = await initWhisper({
      filePath: modelPath,
      useGpu: true,
      useFlashAttn: true
    });
    this.currentModel = model;
  }
```

The `init()` method is idempotent — calling it with the already-loaded model is a no-op. This allows the WebSocket handler to call `switch_model` without checking the current model first. The `release()` method is called before loading a new model to free GPU memory.

**Flash Attention.** The `useFlashAttn: true` flag enables Flash Attention in whisper.cpp, which reduces memory bandwidth usage in the transformer's self-attention layers. On CUDA-capable GPUs, this yields approximately 1.5–2x speedup for the Whisper large model.

**Transcription with streaming partial results:**

```typescript
  async transcribe(
    audioBuffer: ArrayBuffer,
    language: string = "en",
    onNewSegments?: (text: string) => void
  ) {
    const start = performance.now();
    const result = this.context.transcribeData(audioBuffer, {
      language: language,
      maxThreads: 4,
      temperature: 0,
      onNewSegments: (segments) => {
        if (onNewSegments) {
          onNewSegments(segments.result);
        }
      },
    });

    const output = await result.promise;
    const end = performance.now();
    console.log(
      `Native transcription took ${((end-start)/1000).toFixed(2)}s ` +
      `for ${(audioBuffer.byteLength / (16000*2)).toFixed(2)}s of audio`
    );
    return output;
  }
```

The `onNewSegments` callback fires whenever whisper.cpp produces a complete text segment (typically every 0.5–1.0 seconds of audio). These are forwarded to the client as `partial` events, enabling a "live captioning" effect where text appears incrementally rather than all at once after the entire audio is processed.

**Temperature 0.** Setting `temperature: 0` makes the decoder deterministic — it always picks the most likely token at each step. This eliminates the randomness that Whisper normally introduces for creative tasks. For transcription, determinism is desirable: the same audio always produces the same text.

**`maxThreads: 4`.** Whisper.cpp parallelizes the encoder (the transformer that processes the mel spectrogram) across threads. Four threads is a safe default that works well on both quad-core ARM CPUs (Raspberry Pi 4/5) and x86 desktop CPUs without oversubscribing.

### 7.2.4 Model Management (`server/src/models.ts`)

The models module handles file system operations for Whisper ggml model files:

```typescript
export const AVAILABLE_MODELS = [
  "Arabic-1",
  "Arabic-2",
  "large-v3",
  "large-v3-turbo",
  "small"
] as const;

export type WhisperModel = typeof AVAILABLE_MODELS[number];
```

The `AVAILABLE_MODELS` array is declared with `as const` to derive a literal union type, ensuring that model names are type-checked throughout the codebase.

**Model download from HuggingFace:**

```typescript
export async function downloadModel(
  model: WhisperModel,
  onProgress?: (progress: number) => void
) {
  const url =
    `https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-${model}.bin`;
  const dest = getModelPath(model);

  const response = await fetch(url);
  if (!response.ok)
    throw new Error(`Failed to download model: ${response.statusText}`);

  const totalSize = parseInt(
    response.headers.get("content-length") || "0", 10);
  const reader = response.body?.getReader();

  const fileStream = fs.createWriteStream(dest);
  let downloadedSize = 0;

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    fileStream.write(value);
    downloadedSize += value.length;
    if (onProgress && totalSize > 0) {
      onProgress(Math.round((downloadedSize / totalSize) * 100));
    }
  }
  fileStream.end();
}
```

`downloadModel` streams the model file directly to disk without buffering the entire multi-gigabyte file in memory. The `onProgress` callback enables the mobile app to display a download progress bar.

### 7.2.5 Model Inventory

| Model | File Size | Description |
|-------|-----------|-------------|
| `Arabic-1` | 2.9 GB | Custom fine-tuned for Arabic/English (v1) |
| `Arabic-2` | 2.9 GB | Custom fine-tuned for Arabic/English (v2) |
| `large-v3` | 2.9 GB | OpenAI Whisper large-v3 (multilingual) |
| `large-v3-turbo` | 1.6 GB | Optimized large-v3 with faster inference |
| `small` | 466 MB | Lightweight model for CPU/edge deployment |

All models use the quantized ggml format from [whisper.cpp](https://github.com/ggerganov/whisper.cpp). The "Arabic" models are custom-trained for Arabic speech recognition, though their internal architecture matches the standard Whisper large-v3.

The `small` model (466 MB) can run on a Raspberry Pi 4/5 with acceptable latency (2–5 seconds per 1.5-second audio chunk). The larger models require a GPU for real-time performance.

### 7.2.6 WebSocket Protocol — ASR Server

**Connection lifecycle:**

```mermaid
sequenceDiagram
    participant Client
    participant Server as ASR Server
    
    Client->>Server: WebSocket connect ws://host:3000
    Server-->>Client: {"type":"models","available":[...],"downloaded":[...]}
    Client->>Server: {"type":"set_language","language":"ar"}
    Client->>Server: [binary Int16 PCM16 audio]
    Server-->>Client: {"type":"partial","text":"مرحبا"}
    Server-->>Client: {"type":"final","text":"مرحبا بالعالم"}
    Client->>Server: {"type":"reset"}
    Server-->>Client: {"type":"reset"}
```

**Client → Server messages:**

| Type | Payload | Description |
|------|---------|-------------|
| `set_language` | `{ language: "en" \| "ar" }` | Set transcription language |
| `reset` | `{}` | Clear audio buffer |
| `download_model` | `{ model: "large-v3" }` | Download a Whisper model |
| `switch_model` | `{ model: "large-v3" }` | Switch loaded model |
| *(binary)* | Int16Array (PCM16 16kHz mono) | Raw audio data |

**Server → Client messages:**

| Type | Payload | Description |
|------|---------|-------------|
| `models` | `{ available, downloaded }` | Initial model state |
| `partial` | `{ text }` | Interim transcription segment |
| `final` | `{ text }` | Complete transcription result |
| `download_start` | `{ model }` | Model download initiated |
| `download_progress` | `{ model, progress: 0–100 }` | Download % |
| `download_complete` | `{ model, downloaded }` | Download finished |
| `switching_model` | `{ model }` | Model reload in progress |
| `switched_model` | `{ model }` | Model reload complete |
| `reset` | `{}` | Buffer cleared |
| `error` | `{ message }` | Error notification |

The protocol is designed for a single bidirectional WebSocket — no separate event channel (unlike the ASL server's `/ws/events`). This keeps the ASR server simple since there is no passive viewing use case for transcription events.

---

## 7.3 ASL Server — Arabic Sign Language Recognition

The ASL server lives in `Servers/ASL-Server/`. It is a Python FastAPI server that receives live camera frames over WebSocket, runs MediaPipe hand landmark detection, classifies the sign via a Keras neural network, suggests Arabic words via Google Gemini, and produces spoken Arabic output via gTTS.

```mermaid
flowchart TD
    subgraph ASL["ASL Server (FastAPI)"]
        direction TB
        WS["WebSocket /ws<br/>base64 JPEG frames"]
        MP["MediaPipe Hand Landmarker<br/>21 landmarks × 3 = 63 features"]
        KNN["Keras NN<br/>31 classes, 59K params"]
        SB["Stability Buffer<br/>deque maxlen=8"]
        GM["Gemini 2.5 Flash<br/>word suggestion"]
        TTS["gTTS → Arabic MP3 audio"]
        EV["WebSocket Broadcast<br/>/ws (client) + /ws/events (viewers)<br/>prediction, no_hand, word_suggestion<br/>sentence_updated, buffer_cleared, audio"]
        REST_API["REST Endpoints<br/>POST /clear<br/>POST /speak"]

        WS --> MP --> KNN --> SB
        SB -->|"8 frames agree"| GM --> TTS
        SB --> EV
        GM --> EV
        TTS --> EV
        REST_API --> EV
    end

    MobileClient["Mobile App / Client"]
    Viewers["/ws/events Viewers"]

    MobileClient -->|"base64 JPEG"| WS
    EV -->|"broadcast"| MobileClient
    EV -->|"broadcast"| Viewers
```

### 7.3.1 Technology Stack

**Language and framework.** Python 3 with FastAPI + Uvicorn. FastAPI was chosen over Flask for its native WebSocket support (via Starlette's `WebSocket` class) and automatic request validation via Pydantic (though the server uses manual validation for WebSocket JSON).

**Computer vision.** MediaPipe's `HandLandmarker` task model (`hand_landmarker.task`, 7.5 MB) detects 21 3D hand landmarks per frame. The task model format is MediaPipe's recommended format for production deployment — it bundles the model graph and preprocessing into a single file.

**Neural network.** TensorFlow/Keras with a fully connected architecture (63 inputs → 256 → 128 → 64 → 31 outputs, with BatchNormalization and Dropout). The model weights are stored separately as `arabic_asl_model.keras` (744 KB) and loaded via `model.load_weights()`.

**LLM integration.** Google Gemini (`google-genai` library) provides word suggestion from accumulated letter sequences. The server supports model switching between `gemini-2.5-flash`, `gemini-2.0-flash`, `gemini-1.5-flash`, and "disabled".

**Text-to-speech.** gTTS (Google Text-to-Speech) converts Arabic text to MP3 audio. The audio is played locally via pygame's mixer or returned as base64 for remote clients.

**Camera bridge.** `pi_cam_client.py` (216 lines) runs on a Raspberry Pi, capturing frames from `rpicam-vid` (the Pi's camera hardware encoder) and sending them to the ASL server over WebSocket. It also runs a concurrent MJPEG HTTP server so the mobile app can preview the camera feed.

### 7.3.2 Server Architecture (`asl_server.py`, 411 lines)

The server suppresses TensorFlow and MediaPipe log spam by redirecting stderr to `/dev/null` during imports:

```python
_old_stderr = os.dup(2)
_devnull = os.open(os.devnull, os.O_WRONLY)
os.dup2(_devnull, 2)
os.close(_devnull)
```

This is necessary because TensorFlow and MediaPipe emit tens of C++ log lines at startup (e.g., "I0000 00:00:1700000000.000000  123456 device_compiler.h:187] Compiled model using backprop"), which would flood the server log on every restart.

**Command-line configuration:**

```python
parser.add_argument('--port',      type=int, default=8001)
parser.add_argument('--host',      default='0.0.0.0')
parser.add_argument('--model',     default='arabic_asl_model.keras')
parser.add_argument('--class_map', default='class_map.json')
parser.add_argument('--landmarker',default='hand_landmarker.task')
parser.add_argument('--gemini_key', default=None)
parser.add_argument('--pause',     type=float, default=2.0)
parser.add_argument('--confidence',type=float, default=0.3)
parser.add_argument('--stable',    type=int,   default=8)
parser.add_argument('--verbose', action='store_true')
```

All paths are relative to the script's directory, computed via `os.path.dirname(os.path.abspath(__file__))`. This allows the server to be launched from any working directory.

**31 Arabic letter classes.** The `class_map.json` maps indices 0–30 to Romanized letter names. The server converts these to Arabic Unicode characters using a hardcoded dictionary:

```python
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
```

Note that both `Al` and `Alef` map to the same Arabic character `ا`. This is because the dataset uses both names interchangeably for the alef letter.

### 7.3.3 Hand Landmark Extraction

The `extract_landmarks()` function converts a BGR frame (from OpenCV) into a 63-element feature vector:

```python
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
```

**Why normalize relative to the wrist?** Hand position relative to the camera frame varies constantly as the user moves their hand. By subtracting the wrist coordinates (landmark 0, the base of the palm), all 20 remaining landmarks become position-invariant vectors. This means the classifier sees only the *shape* of the hand, not its absolute position in the frame.

The 21 landmarks detected by MediaPipe:

```
    0: WRIST
    1: THUMB_CMC      2: THUMB_MCP      3: THUMB_IP      4: THUMB_TIP
    5: INDEX_FINGER_MCP  6: INDEX_FINGER_PIP  7: INDEX_FINGER_DIP  8: INDEX_FINGER_TIP
    9: MIDDLE_FINGER_MCP 10: MIDDLE_FINGER_PIP 11: MIDDLE_FINGER_DIP 12: MIDDLE_FINGER_TIP
   13: RING_FINGER_MCP  14: RING_FINGER_PIP   15: RING_FINGER_DIP  16: RING_FINGER_TIP
   17: PINKY_MCP       18: PINKY_PIP         19: PINKY_DIP        20: PINKY_TIP
```

Each landmark has (x, y, z) coordinates. After wrist-normalization, the feature vector is 20 landmarks × 3 coordinates = 60 values, plus the wrist itself contributes 3 zeros (wrist.x - wrist.x = 0), for 63 total.

### 7.3.4 Neural Network Architecture

The model is rebuilt from code (not loaded as a full SavedModel) and weights are loaded separately:

```python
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
```

**Architecture rationale:**

- **Input (63)** — 21 hand landmarks × 3 coordinates (x, y, z), wrist-normalized.
- **BatchNormalization** — Normalizes the input distribution to zero mean and unit variance. This is critical because wrist-relative coordinates can have different scales depending on hand distance from the camera.
- **Dense(256) + Dropout(0.4)** — The first hidden layer is the widest (256 neurons) because it must learn high-level shape features from the raw coordinates. The 40% dropout aggressively regularizes against overfitting to the training set's specific hand shapes.
- **Dense(128) + Dropout(0.3)** — Intermediate feature combination. Dropout reduced to 30%.
- **Dense(64) + Dropout(0.2)** — Final feature compression before classification. Dropout reduced to 20% since the layer is closer to the output and has fewer parameters.
- **Dense(31, softmax)** — Output probabilities for each of the 31 Arabic letter classes.

The total parameter count is approximately (63 × 256 + 256) + (256 × 128 + 128) + (128 × 64 + 64) + (64 × 31 + 31) ≈ 16K + 33K + 8K + 2K ≈ 59K parameters. This is small enough for real-time CPU inference at 30+ FPS.

**Prediction:**

```python
def predict_letter(vec):
    probs = np.array(model.predict(vec[np.newaxis], verbose=0)).flatten()
    idx = int(np.argmax(probs))
    name = class_map[str(idx)]
    return name, class_to_arabic(name), float(probs[idx])
```

`model.predict()` expects a batch dimension, so the 63-element vector is wrapped in `np.newaxis` before inference and flattened afterward.

### 7.3.5 Stability Buffer

The stability buffer prevents jittery predictions by requiring N consecutive identical classifications before committing a letter:

```python
stability_queue = deque(maxlen=args.stable)   # default stable=8
# ...
if confidence >= args.confidence:
    stability_queue.append(arabic_letter)
    if len(stability_queue) == args.stable and len(set(stability_queue)) == 1:
        letter_buffer.append(arabic_letter)
        stability_queue.clear()
else:
    stability_queue.clear()
```

**Why 8 frames?** At 15–30 FPS (the typical frame rate from `pi_cam_client.py`), 8 frames represents approximately 0.3–0.5 seconds. This is long enough to filter out transient misclassifications (e.g., during the transition between two hand shapes) but short enough to not feel sluggish. The confidence gate (default 0.3) provides a second filtering layer — low-confidence predictions reset the stability queue entirely.

The algorithm is simple but effective: `len(set(stability_queue)) == 1` checks that all elements in the deque are identical. This is O(n) but n is only 8, so performance is negligible.

### 7.3.6 Gemini Word Suggestion

When the user removes their hand (`vec is None`), the server waits `--pause` seconds (default 2.0) before querying Gemini:

```python
if letter_buffer and gemini_pending and elapsed >= args.pause \
   and not gemini_running and len(letter_buffer) > last_gemini_buffer_len:
    gemini_running = True
    arabic_str = letters_to_arabic(letter_buffer)
    result = ask_gemini(arabic_str)
```

**Why the 2-second pause?** The pause prevents Gemini queries when the user briefly drops their hand between signs. Two seconds is long enough to distinguish between "thinking pause" (where the user intends to continue signing) and "end of word" (where the user is done).

**The prompt sent to Gemini:**

```python
prompt = f"""Given these Arabic letters: {arabic_str}
Suggest the single most likely Arabic word. Account for repeated letters.
Reply in JSON only: {{"arabic": "...", "english": "..."}}"""
```

The "Account for repeated letters" instruction is critical. Arabic sign language often omits repeated letters in gesture sequences (the same hand shape held for different durations can indicate single vs. doubled letters). Gemini's language model can infer the correct spelling from context.

**Parsing Gemini's response:**

```python
def ask_gemini(arabic_str):
    # ...
    response = genai_client.models.generate_content(
        model=current_model,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.1,
            max_output_tokens=1000
        )
    )
    raw = response.text.strip()
    raw = raw.removeprefix('```json').removeprefix('```')
    idx = raw.rfind('```')
    if idx != -1:
        raw = raw[:idx].strip()
    return json.loads(raw)
```

Gemini 2.5 Flash frequently wraps JSON responses in markdown code fences (````json````). The parsing logic strips these fences before calling `json.loads()`. The `temperature=0.1` makes the model nearly deterministic, producing the same word suggestion for the same letter sequence.

**Fallback behavior.** If `GEMINI_API_KEY` is not set, the server disables word suggestion and returns the raw letter sequence instead:

```python
if api_key:
    genai_client = genai.Client(api_key=api_key)
else:
    genai_client = None
    log('No Gemini key set -- word suggestion disabled')
```

### 7.3.7 Text-to-Speech

gTTS converts Arabic text to spoken audio:

```python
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
```

The audio bytes are either:
1. Sent to the WebSocket client as raw bytes (for immediate playback via `ws.send_bytes(audio)`)
2. Returned as base64 via the `POST /speak` REST endpoint (for the mobile app to play)
3. Played locally via pygame.mixer (in the `inference.py` local script)

gTTS streams the synthesized audio directly to a `BytesIO` buffer rather than writing to a file, avoiding disk I/O for every word.

### 7.3.8 WebSocket Protocol — ASL Server

The server exposes two WebSocket endpoints:

**`/ws`** — Primary client endpoint. Sends base64 JPEG frames, receives predictions and audio.

**`/ws/events`** — Passive viewer endpoint. Receives broadcast copies of all events without sending data. Used by the mobile app's ASL screen to display live prediction feedback.

**Client → Server messages (`/ws`):**

| Type | Payload | Description |
|------|---------|-------------|
| `image` | `{ image: "<base64 JPEG>" }` | Camera frame to classify |
| `cmd: clear` | `{ cmd: "clear" }` | Clear all buffers |
| `cmd: get_buffer` | `{ cmd: "get_buffer" }` | Get current letter buffer |
| `cmd: speak` | `{ cmd: "speak", text: "..." }` | Generate TTS audio |
| `cmd: set_model` | `{ cmd: "set_model", model: "..." }` | Switch Gemini model |

**Server → Client messages:**

| Type | Payload | Description |
|------|---------|-------------|
| `prediction` | `{ letter, letter_en, confidence, timestamp, buffer?, buffer_updated? }` | Per-frame prediction |
| `no_hand` | `{ elapsed, remaining, buffer_size }` | No hand detected |
| `word_suggestion` | `{ letters, arabic, english, audio_base64? }` | Gemini word suggestion |
| `sentence_updated` | `{ sentence: [...] }` | Sentence built from words |
| `buffer_cleared` | `{}` | All buffers cleared |
| `error` | `{ message }` | Error notification |
| *(binary)* | raw MP3 bytes | TTS audio for playback |

**REST endpoints:**

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/clear` | POST | Clear all buffers |
| `/speak` | POST | Accepts `{"text": "..."}`, returns `{"audio_base64": "..."}` |

### 7.3.9 Pi Camera Client (`pi_cam_client.py`)

The Raspberry Pi camera client (216 lines) serves two purposes:

1. **WebSocket bridge** — Captures frames from the Pi camera and sends them to the ASL server
2. **MJPEG stream** — Serves a live video preview for the mobile app

**Frame capture.** Two capture modes:

```python
def rpicam_frames():
    proc = start_rpicam()
    buffer = b''
    while True:
        data = proc.stdout.read(8192)
        buffer += data
        a = buffer.find(b'\xff\xd8')    # JPEG start marker
        b = buffer.find(b'\xff\xd9')    # JPEG end marker
        if a != -1 and b != -1 and b > a:
            jpeg = buffer[a:b + 2]
            buffer = buffer[b + 2:]
            yield jpeg
```

`rpicam-vid` is Raspberry Pi's native camera utility, which outputs MJPEG directly from the hardware encoder. The function parses the raw byte stream by finding JPEG start (`0xFF 0xD8`) and end (`0xFF 0xD9`) markers. This avoids the CPU cost of decoding/encoding frames that OpenCV would require.

**MJPEG HTTP server:**

```python
class MJPEGHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/video_feed':
            self.send_response(200)
            self.send_header('Content-Type',
                'multipart/x-mixed-replace; boundary=frame')
            # ...
            while True:
                with jpeg_lock:
                    jpeg = latest_jpeg
                self.wfile.write(b'--frame\r\n')
                self.wfile.write(b'Content-Type: image/jpeg\r\n')
                self.wfile.write(b'\r\n')
                self.wfile.write(jpeg)
                self.wfile.write(b'\r\n')
```

The MJPEG stream uses `multipart/x-mixed-replace`, a content type that lets the server push JPEG frames continuously over a single HTTP connection. The mobile app opens this URL in a WebView to show a live camera preview.

**Thread safety.** The `latest_jpeg` variable is shared between the capture thread (which writes it) and the MJPEG server threads (which read it). A `threading.Lock` protects concurrent access:

```python
latest_jpeg: bytes | None = None
jpeg_lock = threading.Lock()
```

**Why threads instead of asyncio?** The `rpicam-vid` subprocess read is blocking (it reads from a pipe), and Python's asyncio doesn't provide an async file read for subprocess pipes on Linux. Using threads for capture and a `ThreadingMixIn` HTTP server is simpler than architecting an async pipe reader.

### 7.3.10 Local Inference Script (`inference.py`)

The `inference.py` script (299 lines) is a standalone, non-server version of the ASL pipeline that runs directly on a laptop with a webcam. It is used for development and testing.

**Key differences from the server:**

| Aspect | Server (`asl_server.py`) | Local (`inference.py`) |
|--------|--------------------------|----------------------|
| Input | WebSocket (base64 JPEG) | Local webcam (OpenCV) |
| Output | WebSocket JSON + audio | On-screen GUI + pygame audio |
| Gemini | Optional | Always enabled (hardcoded key) |
| Confidence | 0.3 (sensitive) | 0.75 (strict) |
| Stability | 8 frames | 12 frames |
| Word suggestion | After 2s pause | After 2s pause (threaded) |
| Sentence | Accumulated | Per-word history |

The local script includes an OpenCV-based GUI:

```python
draw_text_box(frame, f'Buffer: {buffer_str}', (10, 120), color=WHITE)
draw_landmarks(frame, landmarks, frame_w, frame_h)
```

The `draw_landmarks` function renders the 21 MediaPipe landmarks and their connections (the 21 standard finger-joint connections plus inter-finger connections like 5→9→13→17) directly on the video frame:

```python
connections = [
    (0,1), (1,2), (2,3), (3,4),                                    # thumb
    (0,5), (5,6), (6,7), (7,8),                                    # index
    (0,9), (9,10), (10,11), (11,12),                               # middle
    (0,13), (13,14), (14,15), (15,16),                              # ring
    (0,17), (17,18), (18,19), (19,20),                              # pinky
    (5,9), (9,13), (13,17)                                          # palm base
]
```

**Security note.** The `inference.py` file contains a hardcoded Gemini API key on line 76:

```python
api_key = 'AQ.Ab8RN6Ly1dj8Ft-Ricn4uo4kCFfbSok3FDXYgb8SKXBR6tow6w'
```

This is a security concern — the key is visible in the source repository and should be moved to an environment variable or a `.env` file (the server version already supports this via the `--gemini_key` argument).

---

## 7.4 Deployment

### 7.4.1 ASR Server

```bash
cd Servers/Asr
bun install          # installs whisper.node + CUDA native addon
bun dev:server       # development mode with HMR
# or
NODE_ENV=production bun start:server
```

The server listens on port 3000 by default. Model files (`.bin`) must be present in `models/` or will be downloaded on demand from HuggingFace.

**GPU requirements.** The `@fugood/node-whisper-linux-x64-cuda` native addon requires an NVIDIA GPU with CUDA 12+ and the cuBLAS library. On systems without CUDA, the CPU fallback (`@fugood/node-whisper-linux-x64`) is used automatically, though latency will be significantly higher for large models.

### 7.4.2 ASL Server

```bash
cd Servers/ASL-Server
pip install -r requirements.txt
export GEMINI_API_KEY="your-key-here"
python asl_server.py --port 8001
# or via run_server.sh:
chmod +x run_server.sh && ./run_server.sh
```

The server listens on port 8001 by default. Two model files must be present:
- `arabic_asl_model.keras` (744 KB) — trained Keras weights
- `hand_landmarker.task` (7.5 MB) — MediaPipe hand landmark model

**Pi camera client:**

```bash
python pi_cam_client.py --server ws://localhost:8001/ws --cam rpicam
```

The MJPEG stream is available at `http://<pi-ip>:5000/video_feed` and can be opened in the mobile app's ASL screen WebView.

---

## 7.5 Summary

This chapter described two backend servers that power the Deaf-Mute Assistance Device's core features:

**ASR Server** (254 lines of TypeScript, Bun runtime):
- Receives PCM16 audio chunks over WebSocket with per-connection state
- Accumulates a rolling 60-second buffer and transcribes once 1.5 seconds of audio is available
- Uses `@fugood/whisper.node` for native whisper.cpp inference with CUDA GPU acceleration
- Supports five Whisper ggml models (466 MB to 2.9 GB) with on-demand download from HuggingFace
- Returns partial segments for live captioning and a final result
- Handles model switching, language switching, and buffer resets over the same WebSocket

**ASL Server** (926 lines of Python across three files, FastAPI):
- Receives base64-encoded JPEG frames over WebSocket and returns predictions
- Extracts 21 MediaPipe hand landmarks, normalizes them to the wrist, creating a 63-element feature vector
- Classifies 31 Arabic letter classes via a 59K-parameter Keras neural network (BatchNormalized, 3 hidden layers, dropout)
- Filters predictions through an 8-frame stability buffer to eliminate jitter
- Suggests Arabic words via Google Gemini 2.5 Flash when the user pauses for 2 seconds
- Generates spoken Arabic output via gTTS
- Broadcasts all events to passive `/ws/events` viewers
- Includes a Raspberry Pi camera client with concurrent MJPEG streaming and WebSocket frame sending

Together, these two servers enable the mobile app to transcribe speech in real time and recognize Arabic sign language, with optional LLM-based word suggestion for the sign language pipeline.
