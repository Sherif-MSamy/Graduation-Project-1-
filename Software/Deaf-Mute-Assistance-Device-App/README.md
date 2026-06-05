# Chapter 6: The Mobile Application

### *A React Native Interface for Real-Time Speech Transcription and Sign Language Translation on Smart Glasses*

---

## 6.1 Introduction

The mobile application is the primary user interface for the Deaf-Mute Assistance Device system. It runs on an Android smartphone and communicates with the Raspberry Pi-based smart glasses over **Bluetooth Low Energy (BLE)** for display control, **WebSocket** for audio streaming, and **HTTP** for MJPEG camera feeds. This chapter presents a complete walkthrough of the application — why each component was designed the way it was, how the code works, and how the pieces interconnect.

The application is built with **Expo SDK 54**, **React Native 0.81.5**, and **TypeScript**. It uses **expo-router** for file-based routing and follows a layered architecture: **screens** at the top, **context providers** for global state management, **custom hooks** for reusable logic, **design tokens** for visual consistency, and a **native module** for platform-specific audio routing.

### 6.1.1 Problem Scope

The application addresses three core communication needs for deaf and mute individuals:

1. **Speech-to-Text** — Convert spoken language (English or Arabic) into written text displayed on the phone and simultaneously sent to a head-mounted OLED display
2. **Sign Language Translation** — Recognize Arabic sign language gestures via camera, predict letters and words, and synthesize speech from the assembled sentence
3. **Wearable Integration** — Control smart glasses hardware (OLED brightness, font size, text content) over a low-power BLE link

### 6.1.2 Technology Stack Rationale

| Choice | Rationale |
|--------|-----------|
| **Expo SDK 54** | Managed workflow simplifies native module integration (BLE, audio, file system, notifications). Over-the-air updates via EAS. |
| **React Native 0.81.5** | New Architecture (Fabric renderer + TurboModules) for better JSI interop with native `whisper.rn` library. |
| **TypeScript** | Strict mode enabled. Catches type errors in the complex WebSocket message dispatch and context provider chain. |
| **expo-router** | File-based routing eliminates navigation boilerplate. Deep linking support for future notification-based navigation. |
| **react-native-ble-plx** | Only mature BLE library for RN with HM-10 serial profile support. RXAndroidBLE under the hood for reliable connections. |
| **whisper.rn** | React Native bindings for whisper.cpp. Runs GGUF models on-device via JSI, no JSON bridge overhead. |

### 6.1.3 Version History

| Version | Changes |
|---------|---------|
| 0.1.0 | Basic `react-native-ble-plx` connection to HM-10, hardcoded text sending |
| 0.2.0 | Added `react-native-live-audio-stream` + legacy `transcribeRealtime` |
| 0.3.0 | Migrated to Expo SDK 50, added Pi WebSocket audio source |
| 0.4.0 | Added ASL screen with MJPEG WebView, server-side prediction integration |
| 0.5.0 | Model download manager, dark mode, Arabic language support |
| 0.5.2 | Native `forceSpeaker` module, Gemini word suggestions, sensitivity slider |

---

## 6.2 Architecture Overview

### 6.2.1 Provider Hierarchy

The app follows a provider-based architecture where global state is managed by React Context and consumed by screen components. The nesting order is critical:

```mermaid
graph TD
    Theme[ThemeProvider] --> Download[DownloadProvider]
    Download --> Bluetooth[BluetoothProvider]
    Bluetooth --> Audio[AudioSourceProvider]
    Audio --> Stack[Stack Navigator]
    Stack --> Home[Home / index.tsx]
    Stack --> Settings[Settings]
    Stack --> Trans[Transcription]
    Stack --> ASL[ASL]
    Stack --> Guide[User Guide]
```

This order is intentional:
- **Theme** must wrap everything so that all components can access `colors` and `isDark`
- **Download** is above Bluetooth because model downloads are independent of BLE state; placing it higher prevents unnecessary re-mounts when the BLE connection changes
- **Bluetooth** is above AudioSource because the audio source selection UI references the BLE connection status (e.g., showing "Glasses connected" in the transcription info bar)
- **AudioSource** is the deepest provider because it manages the high-frequency audio pipeline that only the transcription screen depends on — keeping it deep limits re-render propagation

### 6.2.2 Data Flow Diagram

```mermaid
flowchart TD
    subgraph MobileApp[Mobile App]
        Home[Home Screen] --> Providers
        Settings[Settings Screen] --> Providers
        Trans[Transcription Screen] --> Providers
        ASL[ASL Screen] --> Providers
        subgraph Providers[Context Providers]
            Theme[Theme]
            Download[Download]
            Bluetooth[Bluetooth]
            AudioSource[AudioSource]
        end
    end

    Bluetooth -->|BLE / HM-10 / OLED| OLED[0.96 inch OLED Display]
    AudioSource -->|WebSocket / PCM16| AudioPipe[Audio Pipeline / 2 mics]
    ASL -->|HTTP / MJPEG| PiCam[Pi Camera Stream]
    ASL -->|WebSocket| ASLServer[ASL Server / TF+MediaPipe+Gemini]
```

### 6.2.3 Module Dependency Graph

```mermaid
graph TD
    Layout[app/_layout.tsx] --> ThemeCtx[ThemeContext]
    Layout --> DownloadCtx[DownloadContext]
    Layout --> BluetoothCtx[BluetoothContext]
    BluetoothCtx --> BLE[react-native-ble-plx]
    BluetoothCtx --> Location[expo-location]
    DownloadCtx --> FS[expo-file-system]
    DownloadCtx --> Notif[expo-notifications]
    DownloadCtx --> Async[AsyncStorage]
    ThemeCtx --> AudioCtx[AudioSourceContext]
    AudioCtx --> Async2[AsyncStorage]

    subgraph Screens[Screen Hooks]
        useTheme[useTheme] -.-> ThemeCtx
        useDownload[useDownload] -.-> DownloadCtx
        useBluetooth[useBluetooth] -.-> BluetoothCtx
        useAudioSource[useAudioSource] -.-> AudioCtx
    end
```

### 6.2.4 Why React Context over Redux or Zustand

The app manages four global states: theme preference, download progress, BLE connection state, and audio source configuration. These are:

1. **Few in number** — Four contexts, each with 3–7 values
2. **Infrequently updated** — Theme changes rarely, BLE state changes on connect/disconnect, download progress updates at most every 200 ms, audio source changes on user action
3. **Single-user** — No multi-tenant or collaborative state

React Context with `useMemo`-ized provider values avoids the boilerplate of Redux (actions, reducers, middleware, selectors) while providing sufficient performance. Each context exposes a custom hook that throws a descriptive error if used outside its provider:

```typescript
export const useBluetooth = () => {
  const context = useContext(BluetoothContext);
  if (context === undefined) {
    throw new Error('useBluetooth must be used within a BluetoothProvider');
  }
  return context;
};
```

This pattern catches misconfiguration at development time with a clear error message, rather than silently returning `undefined`.

---

## 6.3 The Screens

The app has five screens routed by expo-router from the `app/` directory. Each is a self-contained TypeScript file with its own `StyleSheet` factory function that takes the current theme colors. The factory pattern ensures that styles recompute when the theme changes:

```typescript
export default function Index() {
  const { colors } = useTheme();
  const styles = useMemo(() => getStyles(colors), [colors]);
  // ...
}
```

### 6.3.1 Root Layout (`app/_layout.tsx`)


The entry point renders a branded splash screen for 5 seconds, then fades into the main app. It has two responsibilities:

**Responsibility 1: Provider mounting.** All four context providers are mounted here in the correct nesting order. The `Stack` navigator from expo-router renders inside `AudioSourceProvider`, making the navigation state a child of all providers.

**Responsibility 2: Branded splash.** The splash displays "DEAF MUTE ASSISTANCE DEVICE" in large bold text (34/28 pt) with a blue accent, a divider line, the team name, and supervisor credits:

```typescript
{/* Splash overlay with fade-in/out animation */}
{splashVisible && (
  <Animated.View
    entering={FadeIn}
    exiting={FadeOut.duration(400)}
    style={styles.splashOverlay}
  >
    <View style={styles.centerContent}>
      <Text style={styles.brandFirst}>DEAF MUTE</Text>
      <Text style={styles.brandSecond}>ASSISTANCE DEVICE</Text>
    </View>
    <View style={styles.bottomContent}>
      <View style={styles.divider} />
      <Text style={styles.credit}>Created by</Text>
      <Text style={styles.creditStrong}>Deaf Mute Assistance Device Team</Text>
      <Text style={styles.supervisorLabel}>Supervised by</Text>
      <Text style={styles.supervisorName}>Prof. Sabah Saad</Text>
      <Text style={styles.supervisorName}>Prof. Essam Aloleimi</Text>
    </View>
  </Animated.View>
)}
```

**Why a 5-second splash?** The app loads persisted settings from `AsyncStorage`, initializes the BLE manager, checks for downloaded models, and restores any paused downloads. On a cold start, this takes 2–4 seconds. The 5-second display ensures the splash is visible throughout initialization and provides a professional branded experience.

**Why `Animated.View` with `FadeIn`/`FadeOut` from `react-native-reanimated`?** Reanimated runs animations on the UI thread, not the JS thread. This means the splash fade-out will not stutter even if the JS thread is busy mounting the screen components after `setAppReady(true)`.

### 6.3.2 Home Screen (`app/index.tsx`)


<table>
  <tr>
    <td><img src="Screenshots/wteMain.jpeg" alt="Home Screen — Light Mode" width="280"/></td>
    <td><img src="Screenshots/blkMain.jpeg" alt="Home Screen — Dark Mode" width="280"/></td>
  </tr>
  <tr>
    <td align="center">Light Mode</td>
    <td align="center">Dark Mode</td>
  </tr>
</table>

The home screen is the user's first interaction point. It serves three purposes: showing connection status, configuring the transcription engine, and providing navigation to the main features.

**Connection status bar.** At the top, a row shows the BLE-connected glasses device name (or "No device connected") and the audio source status. The colors change semantically — green for connected, red for disconnected, orange for the Pi microphone WebSocket:

```typescript
const isPiMicConnected = micSource === 'pi_ws' && piWsStatus === 'connected';
// ...
<View style={[styles.statusBar, { backgroundColor: connectedDevice ? colors.statusGreen : colors.statusBlue }]}>
  <CheckIcon width={16} height={16} color={connectedDevice ? colors.success : colors.textTertiary} />
  <Text style={styles.statusText}>
    {connectedDevice ? `Connected: ${connectedDevice.name}` : 'No device connected'}
  </Text>
</View>
```

**Transcription engine configuration.** The user chooses between **Cloud Processing** (remote server) and **Local Processing** (on-device Whisper). This is controlled by a `Switch` component. When cloud is enabled, a type selector (`Picker`-like row of buttons) switches between two modes:

1. **Cloud API** — For use with tunneling services like ngrok. The user enters the full HTTPS URL (e.g., `https://abc123.ngrok-free.dev/`). The app converts it to a WebSocket URL by replacing `http://` with `ws://` and appending `/ws`.
2. **Local IP** — For direct connection to a server on the local network. The user enters `IP:port` (e.g., `192.168.1.100:3000`).

The "Check" button validates connectivity by opening a WebSocket and waiting for `onopen`:

```typescript
const connectToServer = () => {
  setServerStatus('connecting');
  const ws = new WebSocket(wsUrl);
  const timeout = setTimeout(() => {
    ws.close();
    setServerStatus('failed');
  }, 5000);
  ws.onopen = () => {
    clearTimeout(timeout);
    ws.close();
    setServerStatus('connected');
  };
  ws.onerror = () => {
    clearTimeout(timeout);
    setServerStatus('failed');
  };
};
```

**Why a 5-second timeout?** Local network WebSocket connections either succeed in <100 ms or fail after the TCP timeout (~2–3 seconds for a local connection refusal, longer for a no-route-to-host). Five seconds covers both cases without making the user wait too long.

**Model selector.** When local processing is selected, the user picks from downloaded Whisper models. A dropdown shows the available models from `DownloadContext.downloadedModels`, defaulting to `tiny.en`. If no models are downloaded, a "Download a model in Settings" link is shown instead.

**Settings persistence.** Every configurable value is saved to `AsyncStorage` and restored on mount:

```typescript
const loadSettings = async () => {
  const model = await AsyncStorage.getItem('model');
  const remote = await AsyncStorage.getItem('isRemote');
  const savedRemoteType = await AsyncStorage.getItem('remoteType');
  const savedApiUrl = await AsyncStorage.getItem('apiUrl');
  const savedIp = await AsyncStorage.getItem('serverIp');
  const savedPort = await AsyncStorage.getItem('serverPort');
  if (model) setActiveModel(model);
  if (remote) setIsRemote(remote === 'true');
  if (savedRemoteType) setRemoteType(savedRemoteType as 'api' | 'local');
  if (savedApiUrl) setApiUrl(savedApiUrl);
  if (savedIp) {
    setServerAddress(savedPort ? `${savedIp}:${savedPort}` : `${savedIp}:3000`);
  }
};
```

**Why AsyncStorage rather than a database?** The settings are simple key-value pairs (strings, booleans) totaling less than 1 KB. AsyncStorage is asynchronous, built into Expo, requires no schema, and persists through app restarts. It is perfectly suited for this use case. A database like SQLite would be overkill.

**Navigation buttons.** Two large pressable cards lead to the **Transcription** and **Sign Language** screens. The "Start Transcription" button has three states:
- **Enabled** — Model selected (local) or server verified (cloud) → navigates to `/transcription`
- **Disabled + "Select a model"** — Local mode, no model selected
- **Disabled + "Connect to server"** — Cloud mode, server not verified

```typescript
<Pressable
  style={[styles.navButton, { opacity: canTranscribe ? 1 : 0.5 }]}
  disabled={!canTranscribe}
  onPress={() => router.push('/transcription')}
>
  <Text style={styles.navButtonText}>
    {canTranscribe ? 'Start Transcription' : isRemote ? 'Connect to server first' : 'Select a model first'}
  </Text>
</Pressable>
```

### 6.3.3 Settings Screen (`app/settings.tsx`)


<table>
  <tr>
    <td><img src="Screenshots/wteSettings.jpeg" alt="Settings — Light Mode" width="280"/></td>
    <td><img src="Screenshots/blkSettings.jpeg" alt="Settings — Dark Mode" width="280"/></td>
  </tr>
  <tr>
    <td align="center">Light Mode</td>
    <td align="center">Dark Mode</td>
  </tr>
</table>

The settings screen has five vertically stacked panels, each wrapped in a `View` with a section header. A `ScrollView` contains all sections, with `keyboardDidShow` handling to scroll the BLE address input into view.

**Panel 1: Connect to Glasses.** This panel has two subsections:

*Subsection A: BLE Scanning.* Uses `react-native-ble-plx` to scan for HM-10 modules. The scan lifecycle is:

```
User taps "Scan" → requestPermissions() → startDeviceScan() → 10s timeout → stopDeviceScan()
```

On Android 12+, `BLUETOOTH_SCAN` and `BLUETOOTH_CONNECT` are requested separately via `PermissionsAndroid`. On older versions, `ACCESS_FINE_LOCATION` is required (legacy Android BLE requirement). Found devices are displayed as a list with connect buttons:

```typescript
const scanDevices = useCallback(async () => {
  const hasPermission = await requestPermissions();
  if (!hasPermission) return;
  setIsScanning(true);
  setDevices([]);

  manager.startDeviceScan(null, null, (scanError, device) => {
    if (device && device.name) {
      setDevices((prev) =>
        prev.find((d) => d.id === device.id) ? prev : [...prev, device]
      );
    }
  });

  setTimeout(() => {
    manager.stopDeviceScan();
    setIsScanning(false);
  }, 10000);
}, []);
```

When a device is tapped, `connectToDevice()` connects, discovers services and characteristics, and sends a "Connected" signal to the OLED:

```typescript
const connectToDevice = async (device: Device) => {
  const connected = await device.connect();
  const discovered = await connected.discoverAllServicesAndCharacteristics();
  setConnectedDevice(discovered);

  // Signal the OLED that the phone connected
  const sig = Buffer.from("Connected", 'utf-8').toString('base64');
  await discovered.writeCharacteristicWithResponseForService(
    SERVICE_UUID, CHARACTERISTIC_UUID, sig
  );
  return discovered;
};
```

**Why write "Connected" to the OLED on connect?** This serves as a visual confirmation that the BLE link is working. The OLED displays "Connected" for 2 seconds, then returns to the idle screen. It's an end-to-end test the user can see immediately.

*Subsection B: Audio Source.* A row of two buttons selects the microphone source:

| Source | Description |
|--------|-------------|
| Internal Mic | Phone's built-in microphone |
| PI-MICs (WS) | Pi microphone array over WebSocket |

When PI-MICs is selected, a text input appears for the WebSocket URL (default: `ws://192.168.1.65:8765`). The selection is persisted via `AudioSourceContext.setMicSource()`.

**Panel 2: Transcription.** Two controls:

- **Language** — English / Arabic toggle buttons. Persisted as `'language'` in AsyncStorage.
- **Audio Sensitivity** — A `Slider` from `@react-native-community/slider` (0–100%). The sensitivity value affects:
  - The noise gate threshold in the transcription engine (higher = more sensitive)
  - The minimum text length accepted (higher sensitivity = shorter utterances accepted)
  - The VAD threshold in `RealtimeTranscriber` mode

The slider uses a `useRef` to track the current value without causing re-renders on every tick:

```typescript
const [sensitivity, setSensitivity] = useState(50);
const sensitivityRef = useRef(50);

// Sync ref to state
useEffect(() => { sensitivityRef.current = sensitivity; }, [sensitivity]);
```

**Panel 3: Display Control.** Two sliders control the smart glasses OLED:

- **Brightness** (0–100%) — Sends `cmd:brightness:VALUE` over BLE on every tick
- **Font Size** (12–40 pt) — Sends `cmd:font:VALUE` over BLE on every tick

A mode toggle switches between the two sliders to save vertical space:

```typescript
const [activeMode, setActiveMode] = useState<'brightness' | 'font'>('brightness');
const isBrightness = activeMode === 'brightness';
const currentValue = isBrightness ? brightness : fontSize;
```

**Why send BLE commands on every slider tick?** The OLED display updates fast enough (<50 ms latency over BLE) to give real-time visual feedback. The user sees the brightness change as they drag, making calibration intuitive. The HM-10 module handles the high write rate without issues because commands are short ASCII strings (typically 15–25 bytes).

**Panel 4: Models.** This is the most complex panel. It provides:

*A model builder UI* with three selectors:

| Selector | Options | Description |
|----------|---------|-------------|
| Family | Tiny (75 MB), Base (145 MB), Small (480 MB) | Base architecture size |
| Type | English-only, Multilingual | Language support |
| Quantization | Standard, Q5, Q8 | Model compression level |

The estimated file size is computed dynamically:

```typescript
const MODEL_FAMILIES = [
  { id: 'tiny', name: 'Tiny', hasEn: true, baseSize: 75 },
  { id: 'base', name: 'Base', hasEn: true, baseSize: 145 },
  { id: 'small', name: 'Small', hasEn: true, baseSize: 480 },
];

const getEstSize = (familyId: string, quant: string) => {
  const family = MODEL_FAMILIES.find(f => f.id === familyId);
  if (!family) return 0;
  if (quant === 'standard') return family.baseSize;
  if (quant.startsWith('q5')) return Math.round(family.baseSize * 0.38);
  if (quant.startsWith('q8')) return Math.round(family.baseSize * 0.55);
  return family.baseSize;
};
```

The model ID follows the convention: `{family}.{type}` or `{family}` for English-only models (e.g., `tiny.en`, `base`, `small`). For quantized models, the quantization suffix is appended (e.g., `tiny.en.q5_0`).

*A download manager* with four states:

| State | UI | User Action |
|-------|----|-------------|
| Idle | "Download" button | Tap to start |
| Downloading | Progress bar + percentage + "Pause" button | Tap to pause |
| Paused | Progress bar + percentage + "Resume" + "Cancel" buttons | Tap to resume or cancel |
| Completed | "Downloaded" badge + "Delete" button | Tap to delete |

The download uses `expo-file-system`'s `DownloadResumable`:

```typescript
const downloadModel = async (modelId: string) => {
  const fileName = `ggml-${modelId}.bin`;
  const fileUri = MODELS_DIR + fileName;
  const url = `https://huggingface.co/ggerganov/whisper.cpp/resolve/main/${fileName}`;

  downloadResumableRef.current = FileSystem.createDownloadResumable(url, fileUri, {}, callback);
  setDownloadState({ progress: 0, isDownloading: true, isPaused: false, modelId });

  const result = await downloadResumableRef.current.downloadAsync();
  if (result?.status === 200) {
    setDownloadedModels(prev => [...prev, modelId]);
    // Show success notification
  }
};
```

**Why resumable downloads from HuggingFace?** Whisper Small (Q8) is ~260 MB. On a mobile data connection, a dropped signal halfway through would waste time and data. `DownloadResumable` saves HTTP range headers on pause, and the resume data is persisted in AsyncStorage — the download survives app restarts.

**Why use HuggingFace directly instead of a custom server?** HuggingFace hosts hundreds of pre-built GGUF models for whisper.cpp (`ggml-*.bin` files). Using their CDN is free, globally distributed, and requires no server maintenance. The model naming convention (`ggml-{modelId}.bin`) matches their repository structure exactly.

*Downloaded models list.* Below the builder, downloaded models are shown with a "Delete" button each:

```typescript
const deleteModel = async (modelId: string) => {
  const fileUri = MODELS_DIR + `ggml-${modelId}.bin`;
  await FileSystem.deleteAsync(fileUri);
  setDownloadedModels(prev => prev.filter(m => m !== modelId));
};
```

**Panel 5: Appearance.** A single `Switch` toggles dark mode. The change is immediate via `ThemeContext.setDarkMode()`, which persists to AsyncStorage and updates the `colors` object consumed by every screen's `useMemo`-ized styles.

### 6.3.4 Transcription Screen (`app/transcription.tsx`)


<table>
  <tr>
    <td><img src="Screenshots/wteTranscription.jpeg" alt="Transcription — Light Mode" width="280"/></td>
    <td><img src="Screenshots/blkTranscription.jpeg" alt="Transcription — Dark Mode" width="280"/></td>
  </tr>
  <tr>
    <td align="center">Light Mode</td>
    <td align="center">Dark Mode</td>
  </tr>
</table>

This is the most complex screen in the application. It provides real-time speech-to-text using one of four recording strategies, an audio meter for Pi microphone input, a chat-style transcript view, and BLE integration for sending text to the glasses OLED.

#### 6.3.4.1 State Management

The screen uses a mix of React state (for UI updates) and refs (for high-frequency audio data):

| Variable | Type | Why Ref vs State |
|----------|------|------------------|
| `messages` | `string[]` (state) | Renders the transcript list |
| `currentText` | `string` (state) | Renders the active (partial) text |
| `isRecording` | `boolean` (state) | Controls button icons and recording state |
| `btBufferRef` | `Float32Array` (ref) | Accumulates audio chunks <1s without re-rendering |
| `currentTextRef` | `string` (ref) | Read by silence timer without causing closure staleness |
| `lastSentTextRef` | `string` (ref) | Deduplicates text sent to glasses |

```typescript
const btBufferRef = useRef<Float32Array>(new Float32Array(0));
const currentTextRef = useRef("");
const lastSentTextRef = useRef("");
const silenceTimerRef = useRef<number | null>(null);
```

#### 6.3.4.2 The Four Recording Modes

**Mode 1: Remote (Cloud Processing).** Audio is captured from either the Pi microphones (via `onAudioData`) or the phone mic (via `LiveAudioStream`), and streamed over a WebSocket to a Whisper server:

```typescript
// Remote mode initialization
ws.onopen = () => {
  ws.send(JSON.stringify({ type: "set_language", language: selectedLanguage }));
  ws.send(JSON.stringify({ type: "reset" }));

  if (usePiMic) {
    btUnsubRef.current = onAudioData((pcm) => {
      if (ws.readyState === WebSocket.OPEN) {
        ws.send(pcm.buffer.slice(pcm.byteOffset, pcm.byteOffset + pcm.byteLength));
      }
    });
  } else {
    LiveAudioStream.init({ sampleRate: 16000, channels: 1, bitsPerSample: 16, audioSource: 6, bufferSize: 4096 });
    LiveAudioStream.on('data', (d) => {
      const b = Buffer.from(d, 'base64');
      ws.send(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength));
    });
    LiveAudioStream.start();
  }
};

ws.onmessage = (e) => {
  const data = JSON.parse(e.data);
  if (data.type === "partial" || data.type === "final") {
    handleNewTranscription(data.text);
  } else if (data.type === "download_start") {
    setStatus(`Downloading ${data.model}...`);
  } else if (data.type === "error") {
    setStatus("Server Error");
  }
};
```

The server sends JSON messages with type `"partial"` (interim results) or `"final"` (committed text). Both flow through `handleNewTranscription`, but only final results survive the silence-detection auto-finalization.

**Mode 2: Local + Pi Mic.** The primary mode for the smart glasses use case. Audio from the Pi WebSocket is accumulated in `btBufferRef`, chunked into 1-second segments, and transcribed locally via `whisper.rn`:

```typescript
// Accumulate audio from Pi WebSocket
btUnsubRef.current = onAudioData((pcm) => {
  const fl = new Float32Array(pcm.length);
  for (let i = 0; i < pcm.length; i++) fl[i] = pcm[i] / 32768.0;
  const merged = new Float32Array(btBufferRef.current.length + fl.length);
  merged.set(btBufferRef.current, 0);
  merged.set(fl, btBufferRef.current.length);
  btBufferRef.current = merged;
});

// Flush every 500ms, transcribe if we have >=1 second of audio
btFlushTimerRef.current = setInterval(() => {
  const minSamples = 16000; // 1 second at 16 kHz
  if (btBufferRef.current.length < minSamples) return;
  if (btTranscribingRef.current) return; // Don't overlap transcriptions

  const chunk = btBufferRef.current;
  btBufferRef.current = new Float32Array(0);
  void transcribeBtChunk(chunk);
}, 500) as unknown as number;
```

The `transcribeBtChunk` function applies sensitivity-based gain, writes a WAV file, and calls `whisper.rn`:

```typescript
const transcribeBtChunk = async (chunk: Float32Array) => {
  // Apply sensitivity-based gain
  const peakThreshold = 0.02 - 0.000195 * sensVal;
  if (peak < peakThreshold) return; // Noise gate

  const gainCap = sensVal <= 50 ? 5 + (sensVal / 50) * 15 : 20 + ((sensVal - 50) / 50) * 30;
  const gain = Math.min(gainCap, 0.6 / peak);
  const boosted = new Float32Array(chunk.length);
  for (let i = 0; i < chunk.length; i++) {
    let s = chunk[i] * gain;
    if (s > 1) s = 1; else if (s < -1) s = -1;
    boosted[i] = s;
  }

  // Write WAV to cache directory
  const wav = encodeWavPcm16(boosted, 16000);
  const path = `${cacheDir}bt-chunk-${Date.now()}.wav`;
  await FileSystem.writeAsStringAsync(path, wav.toString('base64'), {
    encoding: FileSystem.EncodingType.Base64,
  });

  // Transcribe with whisper.rn
  const result = await whisperContextRef.current.transcribe(path, {
    language: selectedLanguage, beamSize: 1,
  });
  const text = (result?.result ?? '').toString().trim();
  if (text) handleNewTranscription(text);
};
```

**Mode 3: Local + Realtime (VAD).** Uses `whisper.rn`'s `RealtimeTranscriber` which includes built-in Voice Activity Detection. The VAD threshold is derived from the sensitivity slider:

```typescript
const realtime = new RealtimeTranscriber({
  filePath: modelPath!,
  language: selectedLanguage,
  maxLen: 1,
  beamSize: 1,
  realtimeAudioSec: 60,
  vad: {
    enable: true,
    lowThreshold: Math.max(0.1, 0.9 - sensitivityRef.current * 0.007),
    minSpeechDurationMs: 100,
  },
});

realtime.on('transcribe', (data: any) => {
  if (data?.result) handleNewTranscription(data.result);
});
await realtime.start();
realtimeRef.current = realtime;
```

**Why three local modes?** `RealtimeTranscriber` uses VAD to avoid processing silence, but it requires the Pi mic stream (not phone mic). Mode 2 (manual chunking) is a fallback for when VAD is not available. Mode 4 (legacy) exists for phone-mic-only scenarios and uses the older `transcribeRealtime` API.

#### 6.3.4.3 The WAV Encoder

Since `whisper.rn` expects a file path (not a raw audio buffer), audio chunks must be encoded as WAV files:

```typescript
const encodeWavPcm16 = (samples: Float32Array, sampleRate: number): Buffer => {
  const dataSize = samples.length * 2;
  const buf = Buffer.alloc(44 + dataSize);

  // RIFF header
  buf.write('RIFF', 0);
  buf.writeUInt32LE(36 + dataSize, 4);
  buf.write('WAVE', 8);

  // fmt chunk
  buf.write('fmt ', 12);
  buf.writeUInt32LE(16, 16);     // chunk size
  buf.writeUInt16LE(1, 20);      // PCM format
  buf.writeUInt16LE(1, 22);      // mono
  buf.writeUInt32LE(sampleRate, 24);
  buf.writeUInt32LE(sampleRate * 2, 28); // byte rate
  buf.writeUInt16LE(2, 32);      // block align
  buf.writeUInt16LE(16, 34);     // bits per sample

  // data chunk
  buf.write('data', 36);
  buf.writeUInt32LE(dataSize, 40);

  // Sample conversion: Float32 [-1, 1] → Int16
  for (let i = 0; i < samples.length; i++) {
    const s = Math.max(-1, Math.min(1, samples[i]));
    buf.writeInt16LE(
      s < 0 ? Math.round(s * 0x8000) : Math.round(s * 0x7fff),
      44 + i * 2
    );
  }
  return buf;
};
```

The WAV files are written to the cache directory and deleted immediately after transcription to avoid filling storage:

```typescript
// After transcription:
if (path) {
  try { await FileSystem.deleteAsync(path, { idempotent: true }); } catch {}
}
```

#### 6.3.4.4 Noise Filtering

Transcribed text passes through a multi-stage filter before display:

```typescript
const handleNewTranscription = (text: string) => {
  if (!text) return;

  // Stage 1: Deduplicate against the last finalized text
  if (lastSentTextRef.current === "" && sessionPrefixRef.current === "" && lastFinalizedTextRef.current !== "") {
    const trimmedText = text.trim().toLowerCase();
    const trimmedFinalized = lastFinalizedTextRef.current.trim().toLowerCase();
    if (trimmedText.startsWith(trimmedFinalized)) {
      sessionPrefixRef.current = text.slice(0, lastFinalizedTextRef.current.length);
    }
  }

  // Stage 2: Strip session prefix
  let cleanText = text;
  if (sessionPrefixRef.current && text.startsWith(sessionPrefixRef.current)) {
    cleanText = text.slice(sessionPrefixRef.current.length);
  }

  // Stage 3: Deduplicate against last sent text
  if (!cleanText || cleanText === lastSentTextRef.current) return;

  // Stage 4: Reject known noise patterns
  const noisePatterns = [
    /\[BLANK_AUDIO\]/i,          // Whisper hallucination
    /\[music\]/i,                 // Background music tag
    /\[silence\]/i,               // Silence tag
    /\[noise\]/i,                 // Noise tag
    /^[a-zA-Z]{1,2}$/,           // Single or double letters
    /^[bcdfghjklmnpqrstvwxz]{2,}$/i,  // Consonant-only
    /\b(mmm|hmm|uhh|ahh|umm|er|eh)\b/i,  // Hesitation sounds
    /(\S)\1{3,}/,                // Repetition spam (e.g., "aaaa")
  ];
  if (noisePatterns.some(p => p.test(cleanText))) return;

  // Stage 5: Apply minimum length based on sensitivity
  const minTextLen = sensitivityRef.current <= 25 ? 4
    : sensitivityRef.current <= 50 ? 3
    : sensitivityRef.current <= 75 ? 2 : 1;
  if (cleanText.trim().length < minTextLen) return;

  // Stage 6: Accept — update display and send to glasses
  let delta = cleanText.startsWith(lastSentTextRef.current)
    ? cleanText.slice(lastSentTextRef.current.length)
    : " " + cleanText;

  if (delta.trim().length > 0) {
    setCurrentText(cleanText);
    if (glassesConnected) sendData(delta);
    lastSentTextRef.current = cleanText;

    // Reset silence timer
    if (silenceTimerRef.current) clearTimeout(silenceTimerRef.current);
    silenceTimerRef.current = setTimeout(autoFinalize, 1000);
  }
};
```

**Why apply noise filtering at the application level?** Whisper is trained on diverse audio and can hallucinate artifacts like `[BLANK_AUDIO]`, `[music]`, or short consonant strings from background noise. Retraining Whisper to suppress these would require a custom dataset and compute budget. Application-level regex filtering is immediate, transparent, and tunable per deployment.

#### 6.3.4.5 Silence Detection and Auto-Finalization

After 1 second of no new transcription, the current partial text is finalized (moved from `currentText` to `messages`) and the recording session is restarted:

```typescript
const autoFinalize = async () => {
  if (currentTextRef.current.trim().length > 0) {
    setMessages(prev => [...prev, currentTextRef.current]);
    lastFinalizedTextRef.current = currentTextRef.current;
    setCurrentText("");
    lastSentTextRef.current = "";
    sessionPrefixRef.current = "";

    if (isRemote) {
      wsRef.current?.send(JSON.stringify({ type: "reset" }));
    } else {
      await stopRecordingSession();
      setIsRecording(false);
      setTimeout(() => { toggleRecording(); }, 300);
    }
  }
};
```

The 300 ms delay before restarting the recording session prevents Whisper from transcribing the same audio twice by giving the microphone buffer time to clear.

#### 6.3.4.6 Audio Meter

An equalizer-style meter visualizes the Pi microphone input level. It uses 16 vertical bars that update every 70 ms:

```typescript
// Subscribe to audio data
const unsub = onAudioData((pcm) => {
  let sumSq = 0;
  for (let i = 0; i < pcm.length; i++) {
    sumSq += pcm[i] * pcm[i];
  }
  const rms = pcm.length ? Math.sqrt(sumSq / pcm.length) : 0;
  const norm = rms / 32768;
  const lvl = Math.min(1, Math.sqrt(norm) * 3.2);
  if (lvl > btMeterLevelRef.current) btMeterLevelRef.current = lvl;
});

// Update meter bars every 70ms
const timer = setInterval(() => {
  setMeterBars((prev) => {
    const next = prev.slice(1);
    next.push(btMeterLevelRef.current);
    btMeterLevelRef.current *= 0.6; // Decay
    return next;
  });
}, 70);
```

The nonlinear mapping `Math.sqrt(norm) * 3.2` compresses the dynamic range — quiet sounds get a visual boost while loud sounds don't peg the meter, making the bars responsive across all speech levels.

#### 6.3.4.7 UI Layout

The screen layout from top to bottom:

1. **Header** — Back button + "Voice Transcription" title
2. **Info bar** — Six chips showing Mic source, Engine model, Language, Glasses status, Sensitivity %, Server status (when remote)
3. **Audio meter** — 16 animated bars (visible only when Pi mic connected)
4. **Transcription area** — `ScrollView` with message cards (finalized text with speaker icon for TTS) and active text with pulse dot
5. **Footer** — Clear button, Record/Stop toggle, Settings link

Each info chip is a reusable component:

```typescript
function InfoChip({ label, value, color, colors }) {
  return (
    <View style={[chipStyles.chip, { backgroundColor: colors.shade, borderColor: colors.borderLight }]}>
      <Text style={[chipStyles.label, { color: colors.textTertiary }]}>{label}</Text>
      <View style={[chipStyles.dot, { backgroundColor: color }]} />
      <Text style={[chipStyles.value, { color }]} numberOfLines={1}>{value}</Text>
    </View>
  );
}
```

#### 6.3.4.8 Lifecycle Management

The screen cleans up all resources on unmount:

```typescript
useEffect(() => {
  setupApp();
  return () => {
    stopRecordingSession();
    LiveAudioStream.stop();
    if (silenceTimerRef.current) clearTimeout(silenceTimerRef.current);
    Speech.stop();
  };
}, []);
```

`stopRecordingSession` tears down every possible active resource:

```typescript
const stopRecordingSession = async () => {
  // Unsubscribe from Pi mic
  if (btUnsubRef.current) { btUnsubRef.current(); btUnsubRef.current = null; }
  // Clear chunk timer
  if (btFlushTimerRef.current) { clearInterval(btFlushTimerRef.current); btFlushTimerRef.current = null; }
  // Clear audio buffer
  btBufferRef.current = new Float32Array(0);
  btTranscribingRef.current = false;
  // Close WebSocket
  if (wsRef.current) { wsRef.current.close(); wsRef.current = null; }
  // Stop phone mic
  LiveAudioStream.stop();
  // Stop RealtimeTranscriber
  if (realtimeRef.current) {
    await realtimeRef.current.stop();
    await realtimeRef.current.release();
    realtimeRef.current = null;
  }
  // Stop legacy transcribeRealtime
  if (stopLegacyRef.current) { await stopLegacyRef.current(); stopLegacyRef.current = null; }
};
```

**Why tear down everything explicitly instead of relying on component unmount?** The recording uses multiple asynchronous resources (WebSocket, timers, native audio stream, Whisper context). If the user navigates to another screen and back quickly, the old resources must be fully released before new ones are created — otherwise the microphone may be busy (error -100) or the WebSocket may collide.

### 6.3.5 Sign Language Screen (`app/asl.tsx`)


<table>
  <tr>
    <td><img src="Screenshots/wteUserGuideEn.jpeg" alt="Sign Language — Light Mode" width="280"/></td>
    <td><img src="Screenshots/blkUserGuideAR.jpeg" alt="Sign Language — Dark Mode" width="280"/></td>
  </tr>
  <tr>
    <td align="center">Light Mode</td>
    <td align="center">Dark Mode</td>
  </tr>
</table>

The sign language screen connects to two Raspberry Pi services simultaneously: a camera stream for live video and a WebSocket for receiving predictions from the ASL server.

#### 6.3.5.1 Dual-Connection Architecture

**Why two connections?** The MJPEG stream is a simple HTTP feed for displaying live video — it is stateless and stateless. The prediction WebSocket is bidirectional and stateful (the server maintains a letter buffer, sentence state, and Gemini model selection per connection). Decoupling them allows:

- Each service to run on a different machine (camera on Pi, ASL on a laptop with GPU)
- The camera stream to be displayed even if the prediction server is down
- The prediction connection to use exponential backoff reconnection without affecting the video feed

#### 6.3.5.2 MJPEG Stream via WebView

The camera image from `http://<cam-ip>:5000/video_feed` is displayed in a `WebView` using an inline HTML page:

```typescript
const mjpegHtml = useCallback(() => {
  return `
    <html>
    <body style="margin:0;background:#000;display:flex;align-items:center;justify-content:center;height:100%">
      <img src="${mjpegUrlRef.current}"
           style="width:100%;height:100%;object-fit:contain"
           onerror="this.style.display='none'"/>
    </body>
    </html>
  `;
}, []);
```

**Why a WebView instead of `expo-image` or the `Image` component?** The camera stream is an unbounded MJPEG sequence — a series of JPEG frames sent over a single HTTP connection with `Content-Type: multipart/x-mixed-replace; boundary=--frameboundary`. React Native's `Image` component expects a static URL and loads it once. The `WebView` with a native `<img>` tag handles the continuous MJPEG stream natively in the browser engine, which is designed for exactly this use case.

The WebView is configured with `javaScriptEnabled={false}` and `scrollEnabled={false}` to minimize overhead — it's purely a video display.

#### 6.3.5.3 Prediction WebSocket State Machine

The WebSocket connection uses exponential backoff for reconnection:

```mermaid
stateDiagram-v2
    [*] --> Disconnected
    Disconnected --> Connecting: connectWs()
    Connecting --> Connected: ws.onopen
    Connected --> Disconnected: ws.onclose / ws.onerror
    Disconnected --> Connecting: exponential backoff<br/>(1s → 2s → 4s → ... → 30s)
```

```typescript
const connectWs = useCallback(() => {
  if (retryTimeoutRef.current) clearTimeout(retryTimeoutRef.current);
  if (wsRef.current) { wsRef.current.close(); wsRef.current = null; }
  if (!serverIp) return;

  const ws = new WebSocket(`ws://${serverIp}:${port}/ws/events`);

  ws.onopen = () => {
    setConnected(true);
    retryDelayRef.current = 1000; // Reset backoff
    ws.send(JSON.stringify({ cmd: 'set_model', model: geminiModelRef.current }));
  };

  ws.onmessage = (event) => {
    const msg: WsMessage = JSON.parse(event.data);
    switch (msg.type) {
      case 'prediction': /* update letter, confidence, buffer */ break;
      case 'word_suggestion': /* show suggested word, play audio */ break;
      case 'sentence_updated': /* update sentence chips */ break;
      case 'no_hand': /* show no-hand indicator */ break;
      case 'buffer_cleared': /* reset everything */ break;
    }
  };

  ws.onclose = () => {
    setConnected(false);
    const delay = retryDelayRef.current;
    retryDelayRef.current = Math.min(delay * 2, 30000);
    retryTimeoutRef.current = setTimeout(connectWs, delay);
  };

  wsRef.current = ws;
}, [serverIp, port, playBase64Audio]);
```

**Why exponential backoff?** The ASL server may restart or the network may temporarily drop. A fixed retry interval would either be too short (hammering the server) or too long (annoying the user). Exponential backoff from 1 s to 30 s max balances responsiveness with server load.

#### 6.3.5.4 Message Types

The WebSocket receives five message types, each updating different parts of the UI:

**`prediction`** — The server recognized a letter:
```typescript
type Prediction = {
  type: 'prediction';
  letter: string;         // Arabic character (e.g., "ع")
  letter_en: string;      // English name (e.g., "Ain")
  confidence: number;     // 0.0 – 1.0
  buffer?: string[];      // Current letter buffer
  buffer_updated?: boolean;
  timestamp: number;
};
```

**`word_suggestion`** — Gemini LLM suggested a word from the buffer:
```typescript
type WordSuggestion = {
  type: 'word_suggestion';
  letters: string[];
  arabic: string;          // Suggested word in Arabic
  english: string;         // English translation
  audio_base64?: string;   // Optional gTTS audio
};
```

**`sentence_updated`** — The sentence was updated (a word was committed):
```typescript
type SentenceUpdated = {
  type: 'sentence_updated';
  sentence: string[];      // Array of committed words
};
```

**`no_hand`** — No hand detected in the frame:
```typescript
type NoHand = {
  type: 'no_hand';
  elapsed: number;         // Seconds since hand was lost
  remaining: number;       // Seconds until buffer auto-processes
  buffer_size: number;     // Letters in buffer
};
```

**`buffer_cleared`** — Clear signal received.

#### 6.3.5.5 Gemini Integration

The user selects which Gemini model to use for word suggestion:

```typescript
const GEMINI_MODELS = [
  { id: 'gemini-2.5-flash', label: '2.5 Flash' },
  { id: 'gemini-2.0-flash', label: '2.0 Flash' },
  { id: 'gemini-1.5-flash', label: '1.5 Flash' },
  { id: 'disabled', label: 'Disabled' },
] as const;
```

The model preference is sent to the server on connect and whenever it changes:

```typescript
const changeModel = useCallback(async (model: string) => {
  setGeminiModel(model);
  geminiModelRef.current = model;
  await AsyncStorage.setItem(ASL_MODEL_KEY, model);
  if (wsRef.current?.readyState === WebSocket.OPEN) {
    wsRef.current.send(JSON.stringify({ cmd: 'set_model', model }));
  }
}, []);
```

**Why send the model to the server rather than calling Gemini from the app?** The Gemini API key is stored on the server (`.env.example: GEMINI_API_KEY`), not the app. This keeps the key secret and allows the server to manage API rate limits and caching.

#### 6.3.5.6 Text-to-Speech Pipeline

When the user taps "Speak" or "Speak All", the app requests audio from the server:

```typescript
const speakServer = useCallback(async (text: string) => {
  const res = await fetch(`http://${serverIp}:${port}/speak`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
  });
  const data = await res.json();
  if (data.audio_base64) await playBase64Audio(data.audio_base64);
}, [serverIp, port, playBase64Audio]);

const playBase64Audio = useCallback(async (base64: string) => {
  // Set audio mode for speaker playback
  await Audio.setAudioModeAsync({
    playsInSilentModeIOS: true,
    playThroughEarpieceAndroid: false,
  });

  // Write base64 MP3 to cache
  const fileUri = FileSystem.cacheDirectory + 'speak_' + Date.now() + '.mp3';
  await FileSystem.writeAsStringAsync(fileUri, base64, {
    encoding: FileSystem.EncodingType.Base64,
  });

  // Play via expo-av
  const { sound } = await Audio.Sound.createAsync({ uri: fileUri }, { shouldPlay: false });
  soundRef.current = sound;
  sound.setOnPlaybackStatusUpdate((status) => {
    if (status.isLoaded && status.didJustFinish) {
      sound.unloadAsync();
      FileSystem.deleteAsync(fileUri, { idempotent: true }).catch(() => {});
      soundRef.current = null;
    }
  });

  // Force audio to built-in speaker
  await forceSpeaker();
  await sound.playAsync();
}, []);
```

The `forceSpeaker()` call is critical — it routes the TTS audio to the phone's bottom speaker rather than the earpiece, which is inaccessible when the phone is held away from the face during signing.

#### 6.3.5.7 UI Layout

The screen layout:

1. **Header** — Back button, "Sign Language" title, connection status dot
2. **Configuration card** — IP/port inputs for ASL server and camera, Gemini model selector, Start/Stop Stream button
3. **Status row** — Connection status (WS + Camera) with colored dots
4. **Video container** — WebView (MJPEG stream) with prediction overlay (letter, name, confidence) and "No hand" indicator
5. **Buffer card** — Letter buffer chips, word suggestion (Arabic + English), sentence chips, Speak/Clear buttons
6. **Hint text** — Shown when not streaming

The prediction overlay is positioned absolutely over the bottom of the WebView:

```typescript
{currentLetter ? (
  <View style={styles.predictionBar}>
    <Text style={styles.predictionArabic}>{currentLetter}</Text>
    <Text style={styles.predictionName}>{currentLetterEn}</Text>
    <Text style={styles.predictionConf}>{(currentConfidence * 100).toFixed(0)}%</Text>
  </View>
) : null}
```

The buffer and word suggestion area adapts based on what's available:

- **Signing** (buffer has letters) → Row of letter chips
- **Word ready** (prediction made) → Word suggestion card with Arabic + English
- **Sentence** → Horizontal scroll of word chips
- **Idle but streaming** → "Waiting for signs..." placeholder

### 6.3.6 User Guide Screen (`app/user_guide.tsx`)


<table>
  <tr>
    <td><img src="Screenshots/wteUserGuideEn.jpeg" alt="User Guide — English (Light)" width="280"/></td>
    <td><img src="Screenshots/blkUserGuideAR.jpeg" alt="User Guide — Arabic (Dark)" width="280"/></td>
  </tr>
  <tr>
    <td align="center">English — Light</td>
    <td align="center">Arabic — Dark</td>
  </tr>
</table>

A bilingual (English/Arabic) guide with nine sections:

1. **Overview** — Key features summary
2. **Quick Start** — Step-by-step: open app, configure server/model, start transcription
3. **Transcription Engine** — Local vs cloud modes, when to use each
4. **Connecting to Smart Glasses** — BLE pairing steps, audio source selection
5. **Display Control** — Brightness and font size adjustment
6. **Microphone Sensitivity** — Low/medium/high recommendations for different environments
7. **Model Management** — Model sizes, quantization options, storage requirements
8. **Dark Mode** — System follow vs manual toggle
9. **Troubleshooting** — Common issues: glasses won't connect, server unreachable, model download fails, no audio

The content is static JSX with Arabic text supported natively through React Native's Unicode rendering — no special RTL layout configuration is needed since the Arabic content is primarily informational text, not interactive UI.

**Why an in-app guide instead of a PDF or website?** The smart glasses are used in situations where the user may not have access to another device — they may be away from their computer or without internet access. An in-app guide is always available, always offline, and always in sync with the app version.

---

## 6.4 State Management — Context Providers

### 6.4.1 ThemeContext (`context/ThemeContext.tsx`)


The simplest provider. It manages a `isDark` boolean, persists it to AsyncStorage, and provides a `colors` object computed from the active palette:

```typescript
const ThemeContext = createContext<{
  isDark: boolean;
  colors: ThemeColors;
  setDarkMode: (dark: boolean) => void;
} | undefined>(undefined);
```

On mount, it reads the persisted preference or falls back to the system color scheme:

```typescript
const [isDark, setIsDark] = useState(false);

useEffect(() => {
  AsyncStorage.getItem('theme').then((saved) => {
    if (saved === 'light' || saved === 'dark') {
      setIsDark(saved === 'dark');
    } else {
      setIsDark(colorScheme === 'dark'); // System preference
    }
  });
}, []);
```

The `colors` object is derived without `useMemo` because it's a simple ternary — the cost of recomputing it on theme change is negligible:

```typescript
const colors: ThemeColors = isDark ? DarkColors : LightColors;
```

**Why 27 color tokens?** Each token serves a specific visual role:

| Token | Usage |
|-------|-------|
| `background` | Screen backgrounds |
| `card` | Card, panel, and section backgrounds |
| `text` | Primary body text |
| `textSecondary` | Secondary labels and descriptions |
| `textTertiary` | Placeholders and disabled text |
| `accent` | Interactive elements (buttons, links, toggles) |
| `success` / `error` / `warning` / `orange` | Semantic status colors |
| `border` / `borderLight` / `divider` | Borders and separators |
| `shade` / `shadeLight` / `inactive` | Background variations |
| `chipBg` / `chipBorder` | ASL letter chips |
| `meterBar` | Audio meter bars |
| `deleteBg` | Delete button background |
| `statusBlue` / `statusGreen` / `statusOrange` | Status bar backgrounds |

Separating these into semantic tokens rather than generic `grey1`/`grey2` means the entire visual language can be changed by editing two palette objects in `constants/theme.ts`. Adding a new screen or component requires no color decisions — just reference the appropriate token.

The `LightColors` and `DarkColors` palettes each define all 27 tokens. Key differences:

| Token | Light | Dark |
|-------|-------|------|
| `background` | `#F8F9FA` | `#1A1A1A` |
| `card` | `#FFFFFF` | `#2C2C2E` |
| `text` | `#1A1A1A` | `#F2F2F7` |
| `accent` | `#007AFF` | `#0A84FF` |
| `success` | `#34C759` | `#30D158` |

### 6.4.2 DownloadContext (`context/DownloadContext.tsx`)


This context manages the entire lifecycle of Whisper model downloads from HuggingFace.

#### State Machine

```mermaid
stateDiagram-v2
    Idle --> Downloading: downloadModel()
    Downloading --> Paused: pauseDownload()
    Paused --> Downloading: resumeDownload()
    Downloading --> Completed: downloadAsync() OK
    Downloading --> Cancelled: cancelDownload()
    Downloading --> Failed: network error
    Paused --> Cancelled: cancelDownload()
```

The state is tracked in a single object:

```typescript
interface DownloadState {
  progress: number;
  isDownloading: boolean;
  isPaused: boolean;
  modelId: string | null;
}
```

#### Download Implementation

Uses `expo-file-system`'s `DownloadResumable` for HTTP range-request support:

```typescript
const downloadModel = async (modelId: string) => {
  const fileName = `ggml-${modelId}.bin`;
  const fileUri = MODELS_DIR + fileName;
  const url = `https://huggingface.co/ggerganov/whisper.cpp/resolve/main/${fileName}`;

  // Progress callback updates state + notification
  const callback = (downloadProgress) => {
    const progress = downloadProgress.totalBytesWritten / downloadProgress.totalBytesExpectedToWrite;
    setDownloadState(prev => ({ ...prev, progress }));
    updateNotification(progress, modelId, 'downloading');
  };

  downloadResumableRef.current = FileSystem.createDownloadResumable(url, fileUri, {}, callback);
  setDownloadState({ progress: 0, isDownloading: true, isPaused: false, modelId });

  try {
    const result = await downloadResumableRef.current.downloadAsync();
    if (result?.status === 200) {
      setDownloadedModels(prev => [...prev, modelId]);
      updateNotification(1, modelId, 'completed');
    }
  } catch (e) {
    if (!e.message?.includes('cancelled')) {
      updateNotification(downloadState.progress, modelId, 'failed');
    }
  }
};
```

#### Pause/Resume/Cancel

```typescript
const pauseDownload = async () => {
  const pauseResult = await downloadResumableRef.current.pauseAsync();
  if (pauseResult.resumeData) {
    await AsyncStorage.setItem(RESUME_DATA_KEY, pauseResult.resumeData);
  }
  setDownloadState(prev => ({ ...prev, isDownloading: false, isPaused: true }));
};

const resumeDownload = async () => {
  setDownloadState(prev => ({ ...prev, isDownloading: true, isPaused: false }));
  const result = await downloadResumableRef.current.resumeAsync();
  // ... handle result
};

const cancelDownload = async () => {
  await downloadResumableRef.current.cancelAsync();
  await FileSystem.deleteAsync(fileUri, { idempotent: true });
  await clearDownloadState();
};
```

#### Resume Data Persistence

The resume data (HTTP range headers, byte offset) is stored in AsyncStorage. On app launch, `restoreDownload()` checks for paused downloads and recreates the `DownloadResumable`:

```typescript
const restoreDownload = async () => {
  const pausedModelId = await AsyncStorage.getItem(DOWNLOADING_MODEL_KEY);
  const resumeData = await AsyncStorage.getItem(RESUME_DATA_KEY);

  if (pausedModelId && resumeData) {
    downloadResumableRef.current = new FileSystem.DownloadResumable(
      `https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-${pausedModelId}.bin`,
      fileUri, {}, callback, resumeData
    );
    setDownloadState({ progress: 0, isDownloading: false, isPaused: true, modelId: pausedModelId });
  }
};
```

#### Android Notifications

A low-importance notification channel shows download progress without interrupting the user:

```typescript
await Notifications.setNotificationChannelAsync('download-progress-quiet', {
  name: 'Model Downloads',
  importance: Notifications.AndroidImportance.LOW,
  showBadge: false,
  lockScreenVisibility: Notifications.AndroidNotificationVisibility.PUBLIC,
  vibrationPattern: [],
  sound: null,
});
```

Notifications are throttled to at most one every 2 seconds during downloading to avoid overwhelming the system:

```typescript
const updateNotification = async (progress, modelId, status) => {
  const now = Date.now();
  if (status === 'downloading' && now - lastNotificationUpdate.current < 2000) return;
  lastNotificationUpdate.current = now;
  // ... schedule notification
};
```

#### Model Detection

On mount, the context scans the `whisper-models/` directory for GGUF files:

```typescript
const checkDownloadedModels = async () => {
  const files = await FileSystem.readDirectoryAsync(MODELS_DIR);
  const downloaded = files
    .filter(f => f.startsWith('ggml-') && f.endsWith('.bin'))
    .map(f => f.replace('ggml-', '').replace('.bin', ''));
  setDownloadedModels(downloaded);
};
```

The naming convention `ggml-{modelId}.bin` matches HuggingFace's `ggerganov/whisper.cpp` repository exactly.

### 6.4.3 BluetoothContext (`context/BluetoothContext.tsx`)


The BLE layer uses `react-native-ble-plx` to communicate with the HM-10 module on the smart glasses.

**Why HM-10 BLE instead of WiFi or classic Bluetooth?** HM-10 modules based on the TI CC2540 are inexpensive (~$5), ultra-low-power (~1 mA in standby), and well-supported. They present a simple serial UART profile (Service `ffe0`, Characteristic `ffe1`) that accepts arbitrary ASCII strings — ideal for sending OLED commands and text. WiFi would require more power, more setup (SSID/password), and the Raspberry Pi Zero 2 W would need to run a TCP server. Classic Bluetooth has higher power consumption and pairing complexity.

#### Permission Handling

Android's BLE permission requirements vary by version:

| Android Version | Required Permissions |
|----------------|---------------------|
| < 10 | `ACCESS_FINE_LOCATION` |
| 10–11 | `ACCESS_FINE_LOCATION` |
| 12+ | `BLUETOOTH_SCAN` + `BLUETOOTH_CONNECT` |

```typescript
const requestPermissions = async () => {
  const { status: locationStatus } = await Location.requestForegroundPermissionsAsync();
  if (locationStatus !== 'granted') {
    setError('Location permission required for Bluetooth');
    return false;
  }

  if (Platform.Version >= 31) {
    const scanPerm = await PermissionsAndroid.request(PermissionsAndroid.PERMISSIONS.BLUETOOTH_SCAN);
    const connectPerm = await PermissionsAndroid.request(PermissionsAndroid.PERMISSIONS.BLUETOOTH_CONNECT);
    if (scanPerm !== PermissionsAndroid.RESULTS.GRANTED ||
        connectPerm !== PermissionsAndroid.RESULTS.GRANTED) {
      setError('Bluetooth permissions required');
      return false;
    }
  }
  return true;
};
```

#### Scan Lifecycle

The manager scans for 10 seconds, then stops. Found devices are deduplicated by ID:

```typescript
manager.startDeviceScan(null, null, (scanError, device) => {
  if (device && device.name) {
    setDevices((prev) =>
      prev.find((d) => d.id === device.id) ? prev : [...prev, device]
    );
  }
});
setTimeout(() => { manager.stopDeviceScan(); setIsScanning(false); }, 10000);
```

**Why a 10-second scan window?** HM-10 modules advertise every ~100 ms. Ten seconds captures approximately 100 advertisements, which is more than enough to find a nearby module. A longer scan drains the phone battery and keeps the BLE radio active, preventing other Bluetooth operations.

#### Connection and Data Transmission

```typescript
const connectToDevice = async (device: Device) => {
  const connected = await device.connect();
  const discovered = await connected.discoverAllServicesAndCharacteristics();
  setConnectedDevice(discovered);

  // Send "Connected" signal to OLED
  const sig = Buffer.from("Connected", 'utf-8').toString('base64');
  await discovered.writeCharacteristicWithResponseForService(
    SERVICE_UUID, CHARACTERISTIC_UUID, sig
  );
  return discovered;
};

const sendData = async (data: string) => {
  if (!connectedDevice) return;
  const base64Data = Buffer.from(data, 'utf-8').toString('base64');
  await connectedDevice.writeCharacteristicWithResponseForService(
    SERVICE_UUID, CHARACTERISTIC_UUID, base64Data
  );
};
```

**Why `writeCharacteristicWithResponse` instead of `writeCharacteristicWithoutResponse`?** The HM-10 module acknowledges each write with a response packet. `withResponse` waits for this acknowledgment, which allows us to detect transmission failures (e.g., the glasses went out of range). For sending text to a display, the slight throughput reduction (a few ms per write) is negligible compared to the reliability benefit.

### 6.4.4 AudioSourceContext (`context/AudioSourceContext.tsx`)


This context manages the audio input pipeline — either the phone's internal microphone or a WebSocket connection to the Pi's microphone array.

#### The WebSocket Audio Pipeline

```mermaid
flowchart LR
    Mics[Pi Microphones<br/>2× INMP441] --> I2S[I2S Interface]
    I2S --> Beam[Delay-and-Sum<br/>Beamformer]
    Beam --> NR[Wiener Filter<br/>Noise Reduction]
    NR --> WSServer[WebSocket Server<br/>PCM16 16kHz mono]
    WSServer -->|ArrayBuffer| WSClient[Mobile App<br/>WebSocket Client]
    WSClient --> Int16[Int16Array Conversion]
    Int16 --> Gain[2.5× Gain<br/>Int16 Clamping]
    Gain --> Sub[Subscriber Dispatch]
    Sub --> Trans[Transcription Engine]
    Sub --> Meter[Audio Meter]
```

#### WebSocket Lifecycle

```mermaid
flowchart TD
    Start[connectPiWs] --> Disc[disconnectPiWs]
    Disc --> WS[new WebSocket url]
    WS --> Open[ws.onopen]
    Open --> StatusConn[setPiWsStatus connected]
    Open --> Msg[ws.onmessage]
    Msg --> Amplify[2.5× gain]
    Amplify --> Dispatch[dispatch to subscribers]
    WS --> Err[ws.onerror]
    Err --> StatusFail[setPiWsStatus failed]
    WS --> Close[ws.onclose]
    Close --> StatusDisc[setPiWsStatus disconnected]
```

#### Audio Amplification

Quiet audio is amplified by 2.5× with Int16 clamping:

```typescript
ws.onmessage = (e: any) => {
  const pcm16 = new Int16Array(e.data);

  // Compute peak
  let peak = 0;
  for (let i = 0; i < pcm16.length; i++) {
    const a = pcm16[i] < 0 ? -pcm16[i] : pcm16[i];
    if (a > peak) peak = a;
  }

  // Apply 2.5× gain if audio is quiet
  const gain = 2.5;
  if (peak > 0 && peak < 12000) {
    for (let i = 0; i < pcm16.length; i++) {
      const v = Math.round(pcm16[i] * gain);
      pcm16[i] = v > 32767 ? 32767 : v < -32768 ? -32768 : v;
    }
  }

  subscribersRef.current.forEach((cb) => cb(pcm16));
};
```

**Why 2.5× gain with a peak threshold of 12000?** The INMP441 MEMS microphones have a sensitivity of −26 dBFS at 94 dB SPL. In a typical indoor environment, the user's speech at ~60 dB SPL produces a digital signal at about 10–15% of full scale (peak ~5000). The 2.5× gain brings this to ~12500, which is loud but not clipping (32767 is the maximum Int16 value). The 12000 threshold ensures that already-loud audio (peak > 12000, ~73% of full scale) is not amplified further, preventing distortion.

#### Subscriber Pattern

The context uses a `Set` of callbacks rather than React state for audio data:

```typescript
const subscribersRef = useRef<Set<AudioDataCallback>>(new Set());

const onAudioData = useCallback((cb: AudioDataCallback) => {
  subscribersRef.current.add(cb);
  return () => { subscribersRef.current.delete(cb); };
}, []);
```

**Why not use React state for audio?** Audio data arrives at 16,000 samples per second, batched into frames arriving every ~50–200 ms. Setting React state on every frame would cause the entire transcription screen to re-render ~10–20 times per second. The subscriber pattern dispatches audio directly to the transcription engine and audio meter without any React re-render overhead.

#### Auto-Fallback to Internal Microphone

When the Pi WebSocket disconnects or fails, the context automatically switches to the phone's microphone:

```typescript
useEffect(() => {
  if (micSource !== 'pi_ws') return;
  const prev = prevStatusRef.current;
  prevStatusRef.current = piWsStatus;

  if (piWsStatus === 'failed' ||
      (piWsStatus === 'disconnected' && (prev === 'connected' || prev === 'connecting'))) {
    setMicSource('internal');
  }
}, [piWsStatus]);
```

This ensures that even if the Pi loses power or the network drops, the transcription screen can continue using the phone mic without user intervention.

#### Audio Diagnostics

A 1-second interval logs audio stream statistics:

```typescript
audioDiagTimerRef.current = setInterval(() => {
  console.log(
    `[WS-AUDIO] events=${d.events} raw=${d.rawBytes}B/s ` +
    `samples=${d.samples}/s peak=${d.peak} rms=${rms.toFixed(0)}`
  );
  // Reset counters
  d.rawBytes = 0; d.samples = 0; d.sumSq = 0; d.peak = 0; d.events = 0;
}, 1000);
```

These logs are invaluable for debugging audio quality issues — low RMS suggests the microphones are too far from the user, high peak suggests clipping, and zero events means the WebSocket is not receiving data.

---

## 6.5 The Design System (`constants/theme.ts`)


The design system defines 27 semantic color tokens across two palettes and platform-specific font stacks.

### 6.5.1 Color Palette

| Token | Light | Dark | Purpose |
|-------|-------|------|---------|
| `background` | `#F8F9FA` | `#1A1A1A` | Screen backgrounds |
| `card` | `#FFFFFF` | `#2C2C2E` | Card and panel backgrounds |
| `text` | `#1A1A1A` | `#F2F2F7` | Primary body text |
| `textSecondary` | `#8E8E93` | `#8E8E93` | Secondary labels |
| `textTertiary` | `#AEAEB2` | `#636366` | Placeholders, disabled |
| `accent` | `#007AFF` | `#0A84FF` | Interactive elements |
| `success` | `#34C759` | `#30D158` | Connected, ready states |
| `error` | `#FF3B30` | `#FF453A` | Errors, disconnected |
| `warning` | `#FFCC00` | `#FFD60A` | Warning states |
| `orange` | `#FF9500` | `#FF9F0A` | Pi mic indicator |
| `border` | `#E5E5E5` | `#38383A` | Borders |
| `borderLight` | `#E5E5EA` | `#3A3A3C` | Light borders |
| `divider` | `#F2F2F7` | `#3A3A3C` | Section dividers |
| `shade` | `#F2F2F7` | `#3A3A3C` | Section background shades |
| `shadeLight` | `#F8F9FA` | `#2C2C2E` | Lighter shade |
| `inactive` | `#C7C7CC` | `#636366` | Inactive elements |
| `chipBg` | `#FFFFFF` | `#3A3A3C` | ASL letter chip bg |
| `chipBorder` | `#E5E5E5` | `#48484A` | ASL letter chip border |
| `meterBar` | `#E5E5E5` | `#3A3A3C` | Audio meter bars |
| `deleteBg` | `#FFF1F0` | `#3A1A1A` | Delete button bg |
| `statusBlue` | `#E0EEFF` | `#1A2E4A` | Status bar bg (disconnected) |
| `statusGreen` | `#E8F5E9` | `#1A2E1A` | Status bar bg (connected) |
| `statusOrange` | `#FFF4E0` | `#3A2E1A` | Status bar bg (Pi mic) |

### 6.5.2 Typography

Platform-specific font stacks ensure native typographic quality:

```typescript
export const Fonts = Platform.select({
  ios: {
    sans: 'system-ui',
    serif: 'ui-serif',
    rounded: 'ui-rounded',
    mono: 'ui-monospace',
  },
  default: {
    sans: 'normal',
    serif: 'serif',
    mono: 'monospace',
  },
  web: {
    sans: "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
    rounded: "'SF Pro Rounded', 'Hiragino Maru Gothic ProN', sans-serif",
    mono: "SFMono-Regular, Menlo, Monaco, Consolas, monospace",
  },
});
```

**Why platform-specific fonts?** iOS users expect SF Pro's rounded curves; Android users expect Roboto's geometric forms; web users expect system UI fonts that match their OS. Using `Platform.select()` gives each platform its native feel without conditional rendering throughout the app. The `rounded` variant is used sparingly (e.g., the splash screen) to add visual personality on iOS where SF Pro Rounded is available.

---

## 6.6 Custom Hooks (`hooks/`)

Three hooks provide reusable behavior:

### `use-color-scheme.ts`

A direct re-export of React Native's `useColorScheme`. It's isolated in its own file so that the web build can substitute it with a web-safe version:

```typescript
export { useColorScheme } from 'react-native';
```

### `use-color-scheme.web.ts`

The web version handles SSR hydration, where the initial render must match the server output. It returns `'light'` on the first render and switches to the actual preference afterward:

```typescript
import { useColorScheme as useRnColorScheme } from 'react-native';

export function useColorScheme(): 'light' | 'dark' {
  const [hydrated, setHydrated] = useState(false);
  const colorScheme = useRnColorScheme();

  useEffect(() => { setHydrated(true); }, []);

  return !hydrated ? 'light' : colorScheme ?? 'light';
}
```

### `use-theme-color.ts`

A convenience hook that takes a color key and returns the resolved value:

```typescript
export function useThemeColor(colorName: keyof ThemeColors) {
  const { colors } = useTheme();
  return colors[colorName];
}
```

This is used in components that need a single color value without importing the entire theme:

```typescript
const accentColor = useThemeColor('accent');
```

---

## 6.7 The Native Module (`modules/force-speaker/`)

A custom Expo module that forces Android's TTS audio to the built-in speaker.

**Why is this necessary?** Android routes media audio to the earpiece by default in communication mode (`MODE_IN_COMMUNICATION`). When a user is signing with one hand and holding the phone in the other (or the phone is in a pocket), the earpiece is not accessible. This module forces the audio to the bottom-firing speaker.

### TypeScript API

```typescript
import { forceSpeaker } from '../modules/force-speaker/src/ForceSpeaker';

// Use before playing TTS audio:
await forceSpeaker();
await sound.playAsync();
```

The TypeScript file simply bridges to the native module:

```typescript
export async function forceSpeaker(): Promise<void> {
  return await ExpoModules.ForceSpeaker.forceSpeaker();
}
```

### Android Implementation

```kotlin
@ExpoMethod
fun forceSpeaker(promise: Promise) {
  val audioManager = appContext.reactContext?.getSystemService(AUDIO_SERVICE) as AudioManager

  // Set communication mode
  audioManager.mode = AudioManager.MODE_IN_COMMUNICATION
  audioManager.isSpeakerphoneOn = true

  // Android 12+: select built-in speaker as communication device
  if (Build.VERSION.SDK_INT >= 31) {
    val commManager = appContext.reactContext?.getSystemService(AUDIO_SERVICE) as AudioManager
    val devices = commManager.availableCommunicationDevices
    val speaker = devices.find { it.type == AudioDeviceInfo.TYPE_BUILTIN_SPEAKER }
    speaker?.let { commManager.setCommunicationDevice(it) }
  }

  // Disable A2DP sink to prevent routing to Bluetooth headsets
  audioManager.setParameters("a2dp_sink_enabled=false")

  promise.resolve(null)
}
```

**Why disable A2DP?** If the user has Bluetooth headphones connected (e.g., for phone calls), Android may route the TTS audio to the headphones instead of the phone speaker. The `setParameters("a2dp_sink_enabled=false")` call tells the audio HAL to disable A2DP audio sink, forcing audio to the built-in speaker.

---

## 6.8 The Icon Library (`components/Icons.tsx`)


Rather than bundling a third-party icon library that includes hundreds of unused icons, the app defines custom SVG icon components using `react-native-svg`:

| Icon | Lines | Usage |
|------|-------|-------|
| `MicIcon` | 12 | Speaker button on transcript messages |
| `WaveformIcon` | 10 | Audio visualization |
| `StopIcon` | 8 | Stop recording |
| `MicStartIcon` | 11 | Start recording |
| `KeyboardIcon` | 9 | Keyboard input |
| `ClearIcon` | 7 | Clear transcript |
| `BackIcon` | 8 | Navigation back |
| `DownloadIcon` | 10 | Model download |
| `CheckIcon` | 8 | Connection status |
| `SettingsIcon` | 9 | Settings navigation |
| `UserGuideIcon` | 10 | User guide navigation |
| `QuestionMarkIcon` | 8 | Help tooltip |
| `BrightnessIcon` | 9 | Brightness control |
| `FontIcon` | 8 | Font size control |
| `TrashIcon` | 9 | Delete model |
| `PauseIcon` | 7 | Pause download |
| `PlayIcon` | 7 | Resume download |
| `CloseIcon` | 7 | Dismiss |
| `ServerIcon` | 10 | Server status |
| `LockIcon` | 8 | Connection lock |

Each icon is a functional component accepting `width`, `height`, and `color`:

```typescript
export const MicIcon = ({ width = 24, height = 24, color = '#000' }) => (
  <Svg width={width} height={height} viewBox="0 0 24 24" fill="none">
    <Rect x="9" y="2" width="6" height="11" rx="3" stroke={color} strokeWidth="2" fill="none"/>
    <Path d="M5 10a7 7 0 0 0 14 0" stroke={color} strokeWidth="2" fill="none"/>
    <Line x1="12" y1="19" x2="12" y2="22" stroke={color} strokeWidth="2"/>
  </Svg>
);
```

**Why custom icons instead of a library?** Bundle size. `@expo/vector-icons` includes multiple icon fonts (MaterialIcons, Ionicons, FontAwesome) totaling ~500 KB compressed. Our 18 custom SVG icons are ~5 KB. The app does use `@expo/vector-icons`'s `Ionicons` in the ASL screen (for the speaker button and navigation arrow), but the 18 most frequently used icons are custom SVGs.

---

## 6.9 Configuration and Build

### 6.9.1 `app.json`

```json
{
  "expo": {
    "name": "Deaf Mute Assistance Device",
    "version": "0.5.2",
    "newArchEnabled": true,
    "scheme": "deafmuteassistancedevice",
    "orientation": "portrait",
    "android": {
      "usesCleartextTraffic": true,
      "edgeToEdgeEnabled": true,
      "permissions": [
        "INTERNET", "RECORD_AUDIO",
        "BLUETOOTH", "BLUETOOTH_ADMIN",
        "BLUETOOTH_CONNECT", "BLUETOOTH_SCAN",
        "ACCESS_FINE_LOCATION"
      ],
      "package": "com.anonymous.DeafMuteAssistanceDevice"
    },
    "plugins": [
      "expo-router",
      ["react-native-ble-plx", {
        "bluetoothAlwaysPermission": "Allow Deaf Mute Assistance Device to use Bluetooth..."
      }],
      ["expo-build-properties", {
        "android": {
          "compileSdk": 35,
          "targetSdk": 35,
          "extraGradleProps": {
            "reactNativeArchitectures": "arm64-v8a"
          }
        }
      }]
    ]
  }
}
```

**Why `usesCleartextTraffic: true`?** The Pi camera and ASL server communicate over plain HTTP (MJPEG) and WebSocket (`ws://`), not HTTPS. On Android 9+ (API 28+), cleartext traffic is blocked by default by the network security policy. This flag permits cleartext for local network communication with the Pi. In production, the Pi services could be behind a reverse proxy with a self-signed certificate, but that adds complexity with no security benefit on a local LAN.

**Why `reactNativeArchitectures: arm64-v8a`?** Modern Android devices use 64-bit ARM. Excluding 32-bit architectures (`armeabi-v7a`, `x86`) reduces APK size by ~40% and speeds up CI builds. The `whisper.rn` native library only provides `arm64-v8a` builds, so including other architectures would cause a runtime crash on those devices anyway.

**Why `edgeToEdgeEnabled: true`?** Modern Android (15+) supports edge-to-edge rendering where the app draws behind the status bar and navigation bar. This gives the transcription and ASL screens more vertical space for content.

### 6.9.2 Build Profiles (`eas.json`)

```json
{
  "build": {
    "development": {
      "developmentClient": true,
      "distribution": "internal"
    },
    "preview": {
      "distribution": "internal",
      "android": {
        "buildType": "apk",
        "gradleCommand": ":app:assembleRelease -x lint -x lintVitalAnalyzeRelease -PreactNativeArchitectures=arm64-v8a"
      }
    },
    "production": {
      "autoIncrement": true,
      "android": {
        "buildType": "app-bundle"
      }
    }
  }
}
```

| Profile | Output | Use Case |
|---------|--------|----------|
| `development` | Expo dev client | Debug builds with Metro bundler for hot reload |
| `preview` | APK (arm64-v8a) | Internal testing, sideloading to testers |
| `production` | App Bundle (AAB) | Google Play Store submission with auto-versioning |

The `preview` profile skips lint and lintVitalAnalyze to reduce build time from ~15 minutes to ~8 minutes — a significant saving during iterative testing.

### 6.9.3 `package.json` — Key Dependencies

| Category | Packages | Purpose |
|----------|----------|---------|
| **Transcription** | `whisper.rn`, `react-native-live-audio-stream` | On-device Whisper inference + mic capture |
| **BLE** | `react-native-ble-plx` | HM-10 communication for glasses control |
| **Audio** | `expo-audio`, `expo-av` | Microphone permissions, audio playback |
| **AI** | `@google/generative-ai` | (Server-side, via ASL server) |
| **UI** | `react-native-svg`, `expo-linear-gradient`, `expo-blur`, `@expo/vector-icons` | Icons, visual effects |
| **Routing** | `expo-router`, `@react-navigation/bottom-tabs`, `@react-navigation/native` | Screen navigation |
| **Storage** | `@react-native-async-storage/async-storage`, `expo-file-system` | Settings persistence, model storage |
| **Notifications** | `expo-notifications` | Download progress notifications |
| **Media** | `react-native-webview`, `@react-native-community/slider` | MJPEG camera view, sliders |

---

## 6.10 Error Handling and Edge Cases

### 6.10.1 BLE Disconnection

When the glasses go out of range (typically >10 m for HM-10), the BLE write will fail with a "Device disconnected" error. The `sendData` function catches this and updates the UI:

```typescript
const sendData = async (data: string) => {
  if (!connectedDevice) return;
  try {
    const base64Data = Buffer.from(data, 'utf-8').toString('base64');
    await connectedDevice.writeCharacteristicWithResponseForService(
      SERVICE_UUID, CHARACTERISTIC_UUID, base64Data
    );
  } catch (e: any) {
    console.error('Send error:', e);
    setError(e.message);
  }
};
```

The error state is displayed in the settings panel. The user can re-scan and reconnect.

### 6.10.2 WebSocket Failure

Both the audio WebSocket (AudioSourceContext) and the ASL WebSocket (asl.tsx) handle failure gracefully:

- **Audio WS:** Sets `piWsStatus` to `'failed'`, which triggers auto-fallback to the internal microphone
- **ASL WS:** Sets `connected` to `false`, initiates exponential backoff reconnection. The live camera stream continues independently

### 6.10.3 Model Download Failure

Download failures are caught in `DownloadContext.downloadModel()`:

```typescript
try {
  const result = await downloadResumableRef.current.downloadAsync();
  if (result?.status !== 200) {
    throw new Error("Download failed with status " + result.status);
  }
} catch (e: any) {
  if (e.message?.includes('cancelled') || e.message?.includes('paused')) {
    // Handled by pause/cancel functions — no error alert needed
  } else {
    await updateNotification(downloadState.progress, modelId, 'failed');
    Alert.alert("Error", "Failed to download model. Check your internet connection.");
  }
}
```

Notably, cancellation is not treated as an error — the catch block silently ignores `cancelled` and `paused` messages.

### 6.10.4 Microphone Permission Denied

The `requestMicrophonePermission` function returns `false` if the user denies the permission, and the recording toggle exits early:

```typescript
const hasPermission = await requestMicrophonePermission();
if (!hasPermission) return;
```

When using the Pi microphone (which doesn't require phone mic permission), this check is skipped entirely:

```typescript
const usePiMic = piMicConnected;
if (!usePiMic) {
  const hasPermission = await requestMicrophonePermission();
  if (!hasPermission) return;
}
```

### 6.10.5 Server Unreachable

When the remote server is unreachable, the WebSocket `onerror` handler shows an alert:

```typescript
ws.onerror = (e: any) => {
  const errorMsg = e.message || "Connection refused or server unreachable.";
  Alert.alert("Connection Error",
    `Failed to connect to ${trimmedUrl}.\n\n${errorMsg}`);
  setIsRecording(false);
  stopRecordingSession();
};
```

### 6.10.6 Microphone Busy Error

If the microphone is already in use by another app (or a previous recording session wasn't fully cleaned up), Whisper returns a state error:

```typescript
if (errStr.includes("-100")) {
  Alert.alert("Microphone Error",
    "Initialization failed (State: -100). This often happens if the microphone is busy. Restart the app.");
}
```

### 6.10.7 Empty Transcription

If Whisper returns an empty string or only noise-filtered text, the `handleNewTranscription` function exits early at the first check:

```typescript
if (!text) return;
```

### 6.10.8 No-Hand Detection in ASL Mode

When the ASL server detects no hand in the frame, it sends a `no_hand` message. The app displays a "No hand" overlay and shows a countdown until the letter buffer is auto-processed:

```typescript
{noHand && (
  <View style={styles.noHandOverlay}>
    <Text style={styles.noHandText}>No hand</Text>
    <Text style={styles.noHandInfo}>
      Buffer will process in {(noHand.remaining).toFixed(1)}s
    </Text>
  </View>
)}
```

---

## 6.11 Performance Considerations

### 6.11.1 Re-Render Optimization

**`useMemo` for styles.** Every screen wraps its `StyleSheet.create()` call in `useMemo` keyed on `colors`:

```typescript
const styles = useMemo(() => getStyles(colors), [colors]);
```

This ensures styles are only recomputed when the theme changes, not on every render.

**`useCallback` for event handlers.** Functions passed to `WebSocket.onmessage`, `onAudioData`, and `Pressable.onPress` are wrapped in `useCallback` to maintain referential stability.

**Refs for high-frequency data.** Audio data, silence timers, and transcription state use refs rather than state to avoid triggering re-renders on every audio frame:

```typescript
const btBufferRef = useRef<Float32Array>(new Float32Array(0));
const currentTextRef = useRef("");
const silenceTimerRef = useRef<number | null>(null);
```

### 6.11.2 Audio Buffer Management

In Local + Pi Mic mode, audio accumulates in `btBufferRef` and is flushed every 500 ms. The buffer is capped at 1-second chunks — any overflow is discarded when `btTranscribingRef.current` is true (a transcription is in progress). This prevents unbounded memory growth if transcription is slower than real-time.

### 6.11.3 Memory Usage

Whisper models are loaded into memory by `whisper.rn` via JSI (JavaScript Interface), which means the model lives in native memory, not the JS heap. The Tiny model (~75 MB) leaves sufficient headroom on devices with 4+ GB RAM. The Small model (~480 MB) requires a device with at least 6 GB RAM.

### 6.11.4 WebView Overhead

The WebView in the ASL screen is configured with minimal features:

```typescript
<WebView
  source={{ html: mjpegHtml() }}
  originWhitelist={['*']}
  javaScriptEnabled={false}
  scrollEnabled={false}
  bounces={false}
  overScrollMode="never"
/>
```

Disabling JavaScript, scroll, and bounce reduces the WebView's resource usage to the minimum required for MJPEG rendering.

### 6.11.5 Splash Screen Loading Time

The 5-second splash screen masks the initialization time for:
1. Loading persisted settings from AsyncStorage (2–3 reads)
2. Checking for downloaded models (1 directory scan)
3. Restoring paused downloads (1 AsyncStorage read)
4. Initializing the BLE manager (native module load)

On subsequent launches, these operations are faster (disk cache), but the splash duration remains constant for a consistent branded experience.

---

## 6.12 Testing and Debugging

### 6.12.1 Audio Diagnostics

The `AudioSourceContext` logs audio stream statistics every second to the console:

```
[WS-AUDIO] events=12 raw=24576B/s samples=12288/s peak=15600 rms=8234.5 (norm=0.2512) subs=1
```

These logs can be viewed in:
- **Development:** `npx expo start --android` → Metro bundler console
- **Production:** Android Studio Logcat (`adb logcat | grep WS-AUDIO`)

The metrics indicate:
- **events:** Number of WebSocket messages per second (should be ~10–20 at 16 kHz)
- **raw bytes:** Data throughput (should be ~32,000 B/s for 16 kHz PCM16)
- **peak:** Highest sample value (should be below 32767; values consistently near 32767 indicate clipping)
- **rms:** Root-mean-square level (useful for setting gain and sensitivity)
- **subs:** Number of active subscribers (should be 1 when transcription is recording, 0 otherwise)

### 6.12.2 Console Warning Filtering

The transcription screen suppresses known harmless warnings:

```typescript
LogBox.ignoreLogs(['transcribeRealtime', 'Falling back', 'statusBarTranslucent']);
```

And intercepts `console.warn` to filter out noisy `transcribeRealtime` messages from `whisper.rn`:

```typescript
const originalWarn = console.warn;
console.warn = (...args) => {
  const log = args.join(' ');
  if (log.includes('transcribeRealtime') || log.includes('statusBarTranslucent')) return;
  originalWarn(...args);
};
```

### 6.12.3 BLE Error Propagation

BLE errors are stored in `BluetoothContext.error` and displayed in the settings panel. The error is a string that can be shown in an `Alert` or a text element:

```typescript
{error && <Text style={styles.errorText}>{error}</Text>}
```

Common BLE errors and their meaning:
- `"Location permission required for Bluetooth"` — User denied location permission
- `"Bluetooth permissions required"` — User denied BT_SCAN or BT_CONNECT on Android 12+
- `"Device disconnected"` — Glasses went out of range
- `"GATT error"` — HM-10 module communication failure

### 6.12.4 AsyncStorage Inspection

Settings can be inspected (and cleared) in development by navigating to the app's AsyncStorage in the Expo dev tools. The stored keys are:

| Key | Value Type | Description |
|-----|-----------|-------------|
| `theme` | `'light'` \| `'dark'` | Theme preference |
| `model` | `string` | Active Whisper model ID |
| `isRemote` | `'true'` \| `'false'` | Cloud/local toggle |
| `serverIp` | `string` | Server IP address |
| `serverPort` | `string` | Server port |
| `apiUrl` | `string` | Cloud API URL |
| `language` | `'en'` \| `'ar'` | Transcription language |
| `sensitivity` | `string` (number) | Audio sensitivity 0–100 |
| `micSource` | `'internal'` \| `'pi_ws'` | Audio source |
| `piWsUrl` | `string` | Pi WebSocket URL |
| `aslServerIp` | `string` | ASL server IP |
| `aslServerPort` | `string` | ASL server port |
| `aslCamIp` | `string` | Camera IP |
| `aslCamPort` | `string` | Camera port |
| `aslGeminiModel` | `string` | Gemini model ID |
| `whisper_download_resume_data` | `string` | Download resume state |
| `whisper_downloading_model_id` | `string` | Current download model |

---

## 6.13 Screenshots Reference

| Screen | Light Mode | Dark Mode |
|--------|-----------|-----------|
| Home | `Screenshots/wteMain.jpeg` | `Screenshots/blkMain.jpeg` |
| Settings | `Screenshots/wteSettings.jpeg` | `Screenshots/blkSettings.jpeg` |
| Transcription | `Screenshots/wteTranscription.jpeg` | `Screenshots/blkTranscription.jpeg` |
| User Guide (EN) | `Screenshots/wteUserGuideEn.jpeg` | `Screenshots/blkUserGuideEn.jpeg` |
| User Guide (AR) | `Screenshots/wteUserGuideAR.jpeg` | `Screenshots/blkUserGuideAR.jpeg` |
| Splash | `Screenshots/Splash.jpeg` | — |

---

## 6.14 File Inventory

```
app/
├── _layout.tsx         → Root layout with splash and provider hierarchy
├── index.tsx           → Home screen: connection, engine config, navigation
├── settings.tsx        → Five-panel settings: BLE, audio, display, models, theme
├── transcription.tsx   → Real-time ASR with four modes, audio meter, chat UI
├── asl.tsx             → Sign language: MJPEG camera, prediction overlay, TTS
└── user_guide.tsx      → Bilingual user guide (English / Arabic)

context/
├── ThemeContext.tsx     → Dark/light theme with AsyncStorage persistence
├── DownloadContext.tsx  → Whisper model download with pause/resume/cancel
├── BluetoothContext.tsx → HM-10 BLE connectivity for glasses communication
└── AudioSourceContext.tsx → Mic pipeline: internal or Pi WebSocket with amplification

components/
└── Icons.tsx           → 18 custom SVG icon components

constants/
└── theme.ts            → 27 semantic color tokens, 2 palettes, font stacks

hooks/
├── use-color-scheme.ts     → React Native color scheme
├── use-color-scheme.web.ts → Web-safe version
└── use-theme-color.ts      → Resolved color accessor

modules/force-speaker/
├── src/ForceSpeaker.ts          → TypeScript API
└── android/.../ForceSpeakerModule.kt → Native Android implementation

scripts/
├── reset-project.js      → Interactive project reset
└── diagram/generate.py   → Architecture SVG generator

Screenshots/
├── architecture.svg      → System architecture diagram
├── wteMain.jpeg          → Home screen (light mode)
├── blkMain.jpeg          → Home screen (dark mode)
├── wteSettings.jpeg      → Settings (light mode)
├── blkSettings.jpeg      → Settings (dark mode)
├── wteTranscription.jpeg → Transcription (light mode)
├── blkTranscription.jpeg → Transcription (dark mode)
├── wteUserGuideEn.jpeg   → User Guide English (light mode)
├── blkUserGuideEn.jpeg   → User Guide English (dark mode)
├── wteUserGuideAR.jpeg   → User Guide Arabic (dark mode)
└── Splash.jpeg           → Splash screen
```

---

## 6.15 Summary

This chapter presented the mobile application layer of the Deaf-Mute Assistance Device. The app is designed around a **provider-based architecture** where four React Contexts manage theme, downloads, Bluetooth, and audio independently. Five screens each address a specific user task: configuring the system, transcribing speech, translating sign language, adjusting settings, and reading documentation.

The key design decisions made throughout the application are:

| Decision | Rationale |
|----------|-----------|
| **React Context over Redux** | Four global states, single user, infrequent updates |
| **Four transcription modes** | Handles cloud, local, Pi mic, and legacy scenarios |
| **Resumable model downloads** | Large Whisper models over unreliable mobile connections |
| **Subscriber-based audio pipeline** | Avoids React re-render on every 16 kHz audio frame |
| **2.5× audio gain with clamping** | Compensates for quiet MEMS microphones without clipping |
| **WebView for MJPEG display** | Native browser engine handles continuous multipart stream |
| **Exponential backoff reconnection** | Balances responsiveness with server load on ASL WS |
| **5-second branded splash** | Masks provider initialization while displaying credits |
| **Semantic color tokens** | Entire visual language changeable by editing two palette objects |
| **Custom native speaker module** | Android routes TTS to earpiece by default; forceSpeaker fixes this |
| **Noise filtering at app level** | Catches Whisper hallucinations without retraining |
| **Auto-fallback to internal mic** | Transparently handles Pi WebSocket disconnection |

Each decision addressed a specific constraint of the use case: low-cost hardware, unreliable network connectivity, offline operation, and the need for real-time feedback. The result is a mobile application that serves as the central control hub for the Deaf-Mute Assistance Device, bridging speech, sign language, and wearable display into a single, cohesive user experience.
