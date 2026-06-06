# Chapter 6: The Mobile Application

### *A React Native Interface for Real-Time Speech Transcription and Sign Language Translation on Smart Glasses*

---

## 6.1 Introduction

The mobile application is the primary user interface for the Deaf-Mute Assistance Device system. It runs on an Android smartphone and communicates with the Raspberry Pi-based smart glasses over **Bluetooth Low Energy (BLE)** for display control, **WebSocket** for audio streaming, and **HTTP** for MJPEG camera feeds. This chapter explains each component of the application — why it was built the way it was, how the code works, and how the pieces fit together.

The application is built with **Expo SDK 54**, **React Native 0.81.5**, and **TypeScript**. It uses **expo-router** for file-based routing and follows a layered architecture: **screens** at the top, **context providers** for state management, **custom hooks** for reusable logic, **design tokens** for visual consistency, and a **native module** for platform-specific audio routing.

---

## 6.2 Architecture Overview

The app follows a provider-based architecture where global state is managed by React Context and consumed by screen components. The nesting order is critical:

```
ThemeProvider
  └── DownloadProvider
        └── BluetoothProvider
              └── AudioSourceProvider
                    └── Stack Navigator (screens)
```

This order ensures that:
- **Theme** is available everywhere, including download and Bluetooth components
- **Download** state persists across screen transitions
- **Bluetooth** can be accessed by both the settings screen (for pairing) and the transcription screen (for sending text to glasses)
- **AudioSource** (the deepest provider) manages the WebSocket audio pipeline that the transcription screen depends on

**Why Context rather than a state library?** The app has a moderate number of global states (theme, BLE connection, download progress, audio source) and a single user. React Context with `useMemo`-ized values gives us sufficient performance without adding a Redux or Zustand dependency. Each context exposes a custom hook (`useTheme`, `useBluetooth`, etc.) that throws a descriptive error if used outside its provider — a pattern that catches misconfiguration at development time.

---

## 6.3 The Screens

The app has five screens routed by expo-router from the `app/` directory. Each is a self-contained TypeScript file with its own `StyleSheet` factory function that takes the current theme colors.

### 6.3.1 Root Layout (`app/_layout.tsx`)

The entry point. It renders a branded splash screen for 5 seconds showing the team and supervisors, then fades into the main app.

```typescript
export default function Layout() {
  const [appReady, setAppReady] = useState(false);
  const [splashVisible, setSplashVisible] = useState(true);

  useEffect(() => {
    async function prepare() {
      await new Promise((resolve) => setTimeout(resolve, 5000));
      setAppReady(true);
      await SplashScreen.hideAsync();
      setTimeout(() => setSplashVisible(false), 1000);
    }
    prepare();
  }, []);

  return (
    <View style={{ flex: 1 }}>
      <ThemeProvider>
      <DownloadProvider>
        <BluetoothProvider>
        <AudioSourceProvider>
          <Stack screenOptions={{ headerShown: false, animation: "fade" }} />
        </AudioSourceProvider>
        </BluetoothProvider>
      </DownloadProvider>
      </ThemeProvider>

      {splashVisible && (
        <Animated.View entering={FadeIn} exiting={FadeOut.duration(400)}
          style={styles.splashOverlay}>
          <Text style={styles.brandFirst}>DEAF MUTE</Text>
          <Text style={styles.brandSecond}>ASSISTANCE DEVICE</Text>
          <Text style={styles.credit}>Created by Deaf Mute Assistance Device Team</Text>
          <Text style={styles.supervisorLabel}>Supervised by</Text>
          <Text style={styles.supervisorName}>Prof. Sabah Saad</Text>
          <Text style={styles.supervisorName}>Prof. Essam Aloleimi</Text>
        </Animated.View>
      )}
    </View>
  );
}
```

**Why a custom splash instead of the default Expo splash?** The default splash screen is a static image. The custom animated overlay (using `react-native-reanimated`'s `FadeIn`/`FadeOut`) allows us to display supervisor credits and branding while the app initializes its providers and loads persisted settings from `AsyncStorage`.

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

The home screen is the user's first interaction point. It serves three purposes:

**1. Connection overview.** A status bar at the top shows the connected BLE glasses device or "No device connected", and the audio source status (internal mic or PI-MICs WebSocket).

**2. Transcription engine configuration.** The user chooses between **Cloud Processing** (remote server) and **Local Processing** (on-device Whisper). When cloud is enabled, a type selector switches between a full API URL (for ngrok tunnels) and a local IP:port. A "Check" button validates connectivity by opening a WebSocket and waiting for an `onopen` event with a 5-second timeout.

**Why offer both cloud and local?** Local processing (via `whisper.rn`) works offline and has lower latency but is limited to small models on mobile hardware. Cloud processing allows using larger Whisper models (small, medium, large) running on a server with a GPU — at the cost of requiring network connectivity. The user selects based on their use case.

**3. Navigation.** Two large buttons lead to the **Transcription** and **Sign Language** screens. The "Start Transcription" button is disabled until a model is selected (local) or the server is verified (cloud).

All settings are persisted to `AsyncStorage` and restored on mount:

```typescript
const loadSettings = async () => {
  const model = await AsyncStorage.getItem('model');
  const remote = await AsyncStorage.getItem('isRemote');
  const savedApiUrl = await AsyncStorage.getItem('apiUrl');
  const savedIp = await AsyncStorage.getItem('serverIp');
  // ... restore each setting
};
```

**Why AsyncStorage rather than a database?** The settings are simple key-value pairs (strings, booleans) that total less than 1 KB. AsyncStorage is asynchronous, built into Expo, and requires no schema — perfectly suited for this use case.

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

The settings screen has five panels, each addressing a distinct concern:

**Panel 1: Connect to Glasses.** Uses `react-native-ble-plx` to scan for HM-10 BLE modules advertising the serial service UUID (`ffe0`). On Android 12+, it requests `BLUETOOTH_SCAN` and `BLUETOOTH_CONNECT` permissions explicitly. Below the BLE section, the user selects the audio source — either the phone's internal microphone or the Pi's microphone array via WebSocket.

**Panel 2: Transcription.** Language selection (English / Arabic) and audio sensitivity slider (0–100%). The sensitivity affects the noise gate threshold and the minimum text length accepted by the transcription engine.

**Panel 3: Display Control.** Brightness and font size sliders. When a value changes, it's sent immediately over BLE to the glasses:

```typescript
// Inside slider's onValueChange:
sendData(`cmd:brightness:${value}`);
```

**Why send BLE commands on every slider tick rather than on release?** The OLED display on the glasses updates fast enough to give real-time visual feedback. The user sees the brightness change as they drag, making calibration intuitive. The HM-10 module handles the high write rate without issues since commands are short strings.

**Panel 4: Models.** A model builder UI lets the user pick a Whisper model family (Tiny — 75 MB, Base — 145 MB, Small — 480 MB), type (English-only or Multilingual), and quantization (Standard, Q5, Q8). The download manager supports pause, resume, and cancel — important for large models over unreliable mobile connections.

The model download uses `expo-file-system`'s `DownloadResumable`:

```typescript
const fileName = `ggml-${modelId}.bin`;
const url = `https://huggingface.co/ggerganov/whisper.cpp/resolve/main/${fileName}`;

downloadResumableRef.current = FileSystem.createDownloadResumable(url, fileUri, {}, callback);
const result = await downloadResumableRef.current.downloadAsync();
```

**Why resumable downloads?** Whisper Small (Q8) is ~260 MB. On a mobile data connection, a dropped connection halfway through would be frustrating. The resume data is stored in AsyncStorage, so even if the user navigates away, the download can be picked up later.

**Panel 5: Appearance.** Dark mode toggle that persists to AsyncStorage.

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

This is the most complex screen in the application at 1016 lines. It provides real-time speech-to-text using one of four strategies:

| Mode | Trigger | How It Works |
|------|---------|--------------|
| **Remote** | Cloud Processing ON | Audio chunks sent via WebSocket to a cloud server running Whisper. The server returns partial and final JSON responses. |
| **Local + Pi mic** | Cloud OFF, Pi mic ON | PCM16 16 kHz audio from Pi WebSocket is buffered, chunked into 1-second segments, and transcribed locally via `whisper.rn`. |
| **Local + Realtime** | Cloud OFF, Pi mic ON, VAD | Uses `whisper.rn`'s `RealtimeTranscriber` with built-in Voice Activity Detection. |
| **Legacy** | Cloud OFF, internal mic | Falls back to `transcribeRealtime` with the phone's microphone via `react-native-live-audio-stream`. |

**Why four modes?** Each mode optimizes for a different scenario:
- **Remote** offloads computation to a server — essential for large Whisper models that won't run on a phone
- **Local + Pi mic** is the primary mode for the smart glasses use case: the Pi's beamforming microphones capture clean audio, and the phone handles lightweight Whisper inference
- **Local + Realtime** uses VAD to reduce false transcriptions from silence
- **Legacy** exists as a fallback when no Pi hardware is available

The core transcription pipeline has three stages:

**Stage 1: Audio capture.** When using the Pi microphones, audio arrives via the `AudioSourceContext` WebSocket as `Int16Array` buffers. When using the phone mic, `react-native-live-audio-stream` captures base64-encoded PCM16.

**Stage 2: Preprocessing.** Audio is normalized, amplified with adaptive gain (2.5× for quiet audio), and converted to the format expected by the inference engine. For local Whisper, audio is written to a WAV file via `expo-file-system`:

```typescript
const encodeWavPcm16 = (samples: Float32Array, sampleRate: number): Buffer => {
  const buf = Buffer.alloc(44 + samples.length * 2);
  buf.write('RIFF', 0);
  buf.writeUInt32LE(36 + samples.length * 2, 4);
  buf.write('WAVE', 8);
  // ... WAV header fields
  for (let i = 0; i < samples.length; i++) {
    const s = Math.max(-1, Math.min(1, samples[i]));
    buf.writeInt16LE(s < 0 ? Math.round(s * 0x8000) : Math.round(s * 0x7fff), 44 + i * 2);
  }
  return buf;
};
```

**Stage 3: Inference and display.** The transcribed text passes through a noise filter that rejects false positives:

```typescript
const noisePatterns = [
  /\[BLANK_AUDIO\]/i, /\[music\]/i, /\[silence\]/i,
  /^[a-zA-Z]{1,2}$/,                          // single letters
  /\b(mmm|hmm|uhh|ahh|umm|er|eh)\b/i,         // hesitations
  /(\S)\1{3,}/,                                // repetition spam
];
if (noisePatterns.some(p => p.test(cleanText))) return;
```

**Why filter noise at the application level rather than in Whisper?** Whisper can hallucinate brief audio artifacts as short words or sounds like "[BLANK_AUDIO]". Filtering these at the application level is faster than retraining and catches patterns specific to our microphone setup.

The **silence detection** mechanism auto-finalizes partial text after 1 second of silence:

```typescript
if (silenceTimerRef.current) clearTimeout(silenceTimerRef.current);
silenceTimerRef.current = setTimeout(async () => {
  if (currentTextRef.current.trim().length > 0) {
    setMessages(prev => [...prev, currentTextRef.current]);
    setCurrentText("");
    // restart recording session
  }
}, 1000);
```

An **audio meter** visualizes the Pi microphone input with 16 animated bars, updated every 70 ms via a `setInterval` that samples the RMS level from the `onAudioData` callback:

```typescript
const unsub = onAudioData((pcm) => {
  let sumSq = 0;
  for (let i = 0; i < pcm.length; i++) sumSq += pcm[i] * pcm[i];
  const rms = pcm.length ? Math.sqrt(sumSq / pcm.length) : 0;
  btMeterLevelRef.current = Math.min(1, Math.sqrt(rms / 32768) * 3.2);
});
```

When the glasses are connected, finalized text is sent over BLE to the OLED display in real time — the user sees their speech appear on the head-mounted display as they speak.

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

The sign language screen connects to two Raspberry Pi services simultaneously: a **camera stream** (MJPEG over HTTP) for live video display, and a **WebSocket** for receiving predictions from the ASL server.

**Why two connections instead of one?** The MJPEG stream is a simple, low-latency video feed for the user to see themselves signing. The predictions come through a separate WebSocket connection to the ASL server, which runs MediaPipe + TensorFlow inference. Decoupling video display from prediction allows either service to be on a different machine — the camera could be on the Pi while the ASL model runs on a laptop.

The camera is displayed in a `WebView` using an inline HTML page:

```typescript
const mjpegHtml = () => `
  <html>
  <body style="margin:0;background:#000;display:flex;align-items:center;justify-content:center;height:100%">
    <img src="${mjpegUrlRef.current}"
         style="width:100%;height:100%;object-fit:contain"
         onerror="this.style.display='none'"/>
  </body>
  </html>
`;
```

**Why a WebView instead of `expo-image` or `Image` component?** The camera stream is an unbounded MJPEG sequence — a series of JPEG frames sent over a single HTTP connection. React Native's `Image` component expects a static URL. The `WebView` with a native `<img>` tag handles the continuous MJPEG stream natively in the browser engine.

The WebSocket connection receives typed JSON messages:

```typescript
type Prediction = {
  type: 'prediction';
  letter: string;
  letter_en: string;
  confidence: number;
  buffer?: string[];
  buffer_updated?: boolean;
};

type WordSuggestion = {
  type: 'word_suggestion';
  letters: string[];
  arabic: string;
  english: string;
  audio_base64?: string;
};

type NoHand = {
  type: 'no_hand';
  elapsed: number;
  remaining: number;
  buffer_size: number;
};
```

The message handler dispatches each type to a different state update:

```typescript
ws.onmessage = (event) => {
  const msg: WsMessage = JSON.parse(event.data);
  switch (msg.type) {
    case 'prediction':
      setCurrentLetter(msg.letter);
      setCurrentLetterEn(msg.letter_en);
      setCurrentConfidence(msg.confidence);
      break;
    case 'word_suggestion':
      setWordSuggestion(msg);
      if ('audio_base64' in msg && msg.audio_base64) playBase64Audio(msg.audio_base64);
      break;
    case 'no_hand':
      setNoHand(msg);
      break;
  }
};
```

The prediction overlay appears at the bottom of the video feed, showing the recognized Arabic letter, its English name, and confidence percentage. When no hand is detected, a "No hand" indicator appears.

**Why Gemini for word suggestions?** The ASL model recognizes individual letters (31 Arabic signs). To form words, the letter buffer is sent to Google's Gemini API, which suggests the most likely word. This bridges the gap between letter-by-letter signing and natural communication. The user can select from four options: Gemini 2.5 Flash, 2.0 Flash, 1.5 Flash, or disabled (raw letters only).

For **Text-to-Speech**, the app calls the ASL server's `/speak` REST endpoint, which returns base64-encoded MP3 audio generated by gTTS:

```typescript
const speakServer = async (text: string) => {
  const res = await fetch(`http://${serverIp}:${port}/speak`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
  });
  const data = await res.json();
  if (data.audio_base64) await playBase64Audio(data.audio_base64);
};
```

The audio is played via `expo-av`, and the native `forceSpeaker` module ensures it routes to the built-in speaker rather than the earpiece — critical when the user is wearing the smart glasses and holding the phone at a distance.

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

A bilingual (English/Arabic) guide with nine sections explaining every feature of the app. The content is static JSX with Arabic text supported natively through React Native's Unicode rendering.

**Why an in-app guide instead of a PDF or website?** The smart glasses are used in situations where the user may not have access to another device. Having the guide built into the app ensures it's always available, even offline.

---

## 6.4 State Management — Context Providers

### 6.4.1 ThemeContext (`context/ThemeContext.tsx`)

```typescript
const ThemeColors interface {
  background: string; card: string; text: string;
  textSecondary: string; textTertiary: string;
  accent: string; success: string; error: string;
  warning: string; orange: string;
  border: string; borderLight: string; divider: string;
  shade: string; shadeLight: string; inactive: string;
  chipBg: string; chipBorder: string; meterBar: string;
  deleteBg: string;
  statusBlue: string; statusGreen: string; statusOrange: string;
}
```

**Why 27 color tokens?** Each token serves a specific visual role — `shade` for section backgrounds, `chipBg` for letter chips in the ASL screen, `meterBar` for audio meter bars. Separating these into semantic tokens rather than using generic `grey1`/`grey2` means we can change the entire visual language by editing two palette objects.

The theme is persisted to `AsyncStorage` under the `theme` key. On first launch, `useColorScheme()` from React Native detects the system preference.

### 6.4.2 DownloadContext (`context/DownloadContext.tsx`)

This context manages the entire lifecycle of Whisper model downloads from HuggingFace:

```
States: idle → downloading → paused → downloading → completed
                                  → cancelled
                                  → failed
```

Key design decisions:

**Pause/Resume via `DownloadResumable`:** The `expo-file-system` library provides a `DownloadResumable` class that saves resume data (HTTP range headers, byte offset) on pause. This data is stored in AsyncStorage, allowing downloads to survive app restarts.

**Android notification channel:** A low-importance notification channel (`download-progress-quiet`) shows download progress without vibrating or making sounds — respectful of the user's focus while still providing visibility.

```typescript
await Notifications.setNotificationChannelAsync('download-progress-quiet', {
  name: 'Model Downloads',
  importance: Notifications.AndroidImportance.LOW,
  showBadge: false,
  vibrate: false,
  sound: null,
});
```

**Model storage:** Models are saved to `whisper-models/` in the app's document directory. The context scans this directory on mount to populate `downloadedModels`. Each model file follows the naming convention `ggml-<modelId>.bin`, matching HuggingFace's `whisper.cpp` repository.

### 6.4.3 BluetoothContext (`context/BluetoothContext.tsx`)

The BLE layer uses `react-native-ble-plx` to communicate with the HM-10 module on the smart glasses.

**Why HM-10 BLE instead of WiFi or classic Bluetooth?** HM-10 modules are inexpensive (~$5), low-power, and well-supported. They present a simple serial UART profile (Service `ffe0`, Characteristic `ffe1`) that accepts arbitrary strings — perfect for sending commands and text to the OLED display.

The context handles three concerns:

**1. Permissions.** Android 12+ requires `BLUETOOTH_SCAN` and `BLUETOOTH_CONNECT` at runtime, plus `ACCESS_FINE_LOCATION` for BLE scanning on older versions:

```typescript
const requestPermissions = async () => {
  await Location.requestForegroundPermissionsAsync();
  if (Platform.Version >= 31) {
    await PermissionsAndroid.request(PermissionsAndroid.PERMISSIONS.BLUETOOTH_SCAN);
    await PermissionsAndroid.request(PermissionsAndroid.PERMISSIONS.BLUETOOTH_CONNECT);
  }
};
```

**2. Scanning.** `manager.startDeviceScan()` is called with a 10-second timeout. Devices are deduplicated by ID:

```typescript
manager.startDeviceScan(null, null, (error, device) => {
  if (device && device.name) {
    setDevices((prev) =>
      prev.find((d) => d.id === device.id) ? prev : [...prev, device]
    );
  }
});
setTimeout(() => { manager.stopDeviceScan(); setIsScanning(false); }, 10000);
```

**3. Data transmission.** Text is written to characteristic `ffe1` with response, encoded as base64:

```typescript
const sendData = async (data: string) => {
  const base64Data = Buffer.from(data, 'utf-8').toString('base64');
  await connectedDevice.writeCharacteristicWithResponseForService(
    SERVICE_UUID, CHARACTERISTIC_UUID, base64Data
  );
};
```

**Why `withResponse` instead of `withoutResponse`?** The HM-10 module acknowledges each write, which allows us to detect transmission errors. For the use case of sending text to a display, the slight throughput reduction is acceptable.

### 6.4.4 AudioSourceContext (`context/AudioSourceContext.tsx`)

This context manages the audio input pipeline — either the phone's internal microphone or a WebSocket connection to the Pi's microphone array.

**The WebSocket audio pipeline:**

```
Pi Microphones → I2S → Beamforming → Noise Reduction → WebSocket Server
                                                          ↓
Mobile App ← PCM16 ArrayBuffer ← WebSocket Client ←───┘
                                                          ↓
                                                   Audio Amplification (2.5× gain)
                                                          ↓
                                                   Subscribers (Transcription, Meter)
```

The WebSocket receives raw PCM16 data as `ArrayBuffer`:

```typescript
ws.onmessage = (e: any) => {
  const pcm16 = new Int16Array(e.data);

  // Amplify quiet audio (2.5× gain, clamped to Int16 range)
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

**Why amplify quiet audio?** The INMP441 MEMS microphones on the Pi are sensitive but the user's voice may be quiet depending on headset fit. A fixed 2.5× gain with clamping ensures quiet speech is audible without clipping loud speech.

The context uses a **subscriber pattern** (`onAudioData` returns an unsubscribe function) rather than passing audio through React state, which would cause unnecessary re-renders of the entire component tree on every audio frame:

```typescript
const onAudioData = useCallback((cb: AudioDataCallback) => {
  subscribersRef.current.add(cb);
  return () => { subscribersRef.current.delete(cb); };
}, []);
```

**Auto-fallback:** When the Pi WebSocket disconnects or fails, the context automatically switches to the internal microphone:

```typescript
useEffect(() => {
  if (piWsStatus === 'failed' ||
      (piWsStatus === 'disconnected' && prevStatus === 'connected')) {
    setMicSource('internal');
  }
}, [piWsStatus]);
```

A 1-second diagnostic interval logs audio statistics (events/s, bytes/s, peak, RMS) to the console, aiding debugging of audio quality issues:

```typescript
audioDiagTimerRef.current = setInterval(() => {
  console.log(`[WS-AUDIO] events=${d.events} raw=${d.rawBytes}B/s peak=${d.peak} rms=${rms.toFixed(0)}`);
  // reset counters
}, 1000);
```

---

## 6.5 The Design System (`constants/theme.ts`)

The design system defines 27 semantic color tokens across two palettes (Light and Dark) and platform-specific font stacks.

**Why platform-specific fonts?** iOS users expect SF Pro's rounded aesthetics; Android users expect Roboto; web users expect system UI fonts. Using `Platform.select()` gives each platform its native feel without conditional rendering throughout the app:

```typescript
export const Fonts = Platform.select({
  ios: {
    sans: 'system-ui',
    rounded: 'ui-rounded',
    mono: 'ui-monospace',
  },
  default: {
    sans: 'normal',
    serif: 'serif',
    mono: 'monospace',
  },
  web: {
    sans: "system-ui, -apple-system, BlinkMacSystemFont, ...",
    rounded: "'SF Pro Rounded', ...",
  },
});
```

---

## 6.6 Custom Hooks (`hooks/`)

Three hooks provide reusable behavior:

- **`use-color-scheme.ts`** — A re-export of React Native's `useColorScheme`. Separated into its own file so it can be replaced with a web-safe version in `use-color-scheme.web.ts` (Expo's web bundler picks the `.web.ts` file automatically).

- **`use-theme-color.ts`** — A convenience hook that takes a color key (e.g., `'accent'`) and returns the resolved value from the current theme palette:

```typescript
export function useThemeColor(colorName: keyof ThemeColors) {
  const { colors } = useTheme();
  return colors[colorName];
}
```

---

## 6.7 The Native Module (`modules/force-speaker/`)

A custom Expo module that forces Android's TTS audio to the built-in speaker.

**Why is this necessary?** Android routes media audio to the earpiece by default in communication mode. When a user is signing with one hand and holding the phone in the other, the earpiece is not accessible. This module forces the audio to the bottom-firing speaker.

**TypeScript API:**
```typescript
export function forceSpeaker(): Promise<void>
```

**Android implementation** (`ForceSpeakerModule.kt`):
```kotlin
@ExpoMethod
fun forceSpeaker(promise: Promise) {
  val audioManager = appContext.reactContext?.getSystemService(AUDIO_SERVICE) as AudioManager
  audioManager.mode = AudioManager.MODE_IN_COMMUNICATION
  audioManager.isSpeakerphoneOn = true

  if (Build.VERSION.SDK_INT >= 31) {
    val commManager = appContext.reactContext?.getSystemService(AUDIO_SERVICE) as AudioManager
    val devices = commManager.availableCommunicationDevices
    val speaker = devices.find { it.type == AudioDeviceInfo.TYPE_BUILTIN_SPEAKER }
    speaker?.let { commManager.setCommunicationDevice(it) }
  }

  // Disable A2DP to prevent routing to Bluetooth headsets
  audioManager.setParameters("a2dp_sink_enabled=false")
  promise.resolve(null)
}
```

---

## 6.8 The Icon Library (`components/Icons.tsx`)

Rather than bundling a third-party icon library that includes hundreds of unused icons, the app defines **18 custom SVG icon components** using `react-native-svg`. Each icon is a small functional component (5–15 lines) that accepts `width`, `height`, and `color` props and renders a simple path:

```typescript
export const MicIcon = ({ width = 24, height = 24, color = '#000' }) => (
  <Svg width={width} height={height} viewBox="0 0 24 24" fill="none">
    <Rect x="9" y="2" width="6" height="11" rx="3" stroke={color} strokeWidth="2" fill="none"/>
    <Path d="M5 10a7 7 0 0 0 14 0" stroke={color} strokeWidth="2" fill="none"/>
    <Line x1="12" y1="19" x2="12" y2="22" stroke={color} strokeWidth="2"/>
  </Svg>
);
```

**Why custom icons instead of a library?** Bundle size. `@expo/vector-icons` includes multiple icon fonts (MaterialIcons, Ionicons, FontAwesome) totaling ~500 KB compressed. Our 18 custom SVG icons are ~5 KB. The app does use `@expo/vector-icons`'s `Ionicons` in the ASL screen (for the speaker button), but the frequently used icons in the navigation bar and transcription controls are custom.

---

## 6.9 Configuration and Build

### 6.9.1 `app.json`

```json
{
  "expo": {
    "name": "Deaf Mute Assistance Device",
    "version": "0.5.2",
    "newArchEnabled": true,
    "android": {
      "usesCleartextTraffic": true,
      "edgeToEdgeEnabled": true,
      "permissions": [
        "INTERNET", "RECORD_AUDIO", "BLUETOOTH",
        "BLUETOOTH_CONNECT", "BLUETOOTH_SCAN",
        "ACCESS_FINE_LOCATION"
      ]
    },
    "plugins": [
      "expo-router",
      ["react-native-ble-plx", {
        "bluetoothAlwaysPermission": "Allow Deaf Mute Assistance Device to use Bluetooth..."
      }],
      ["expo-build-properties", {
        "android": {
          "compileSdk": 35, "targetSdk": 35,
          "extraGradleProps": {
            "reactNativeArchitectures": "arm64-v8a"
          }
        }
      }]
    ]
  }
}
```

**Why `usesCleartextTraffic: true`?** The Pi camera and ASL server communicate over plain HTTP (MJPEG) and WebSocket (`ws://`), not HTTPS. On Android 9+, cleartext traffic is blocked by default. This flag is required for local network communication with the Pi.

**Why `reactNativeArchitectures: arm64-v8a`?** Modern Android devices use 64-bit ARM. Excluding 32-bit architectures (`armeabi-v7a`, `x86`) reduces APK size by ~40% and speeds up builds. The `whisper.rn` native library only provides `arm64-v8a` builds anyway.

### 6.9.2 Build Profiles (`eas.json`)

| Profile | Output | Use |
|---------|--------|-----|
| `development` | Development client | Debug builds with Metro bundler |
| `preview` | APK (arm64-v8a) | Internal testing, sideloading |
| `production` | App Bundle (AAB) | Google Play Store submission |

The `preview` profile skips linting to speed up builds:
```json
"preview": {
  "android": {
    "gradleCommand": ":app:assembleRelease -x lint -x lintVitalAnalyzeRelease"
  }
}
```

---

## 6.10 Screenshots Reference

| Screen | Light Mode | Dark Mode |
|--------|-----------|-----------|
| Home | `Screenshots/wteMain.jpeg` | `Screenshots/blkMain.jpeg` |
| Settings | `Screenshots/wteSettings.jpeg` | `Screenshots/blkSettings.jpeg` |
| Transcription | `Screenshots/wteTranscription.jpeg` | `Screenshots/blkTranscription.jpeg` |
| User Guide (EN) | `Screenshots/wteUserGuideEn.jpeg` | `Screenshots/blkUserGuideEn.jpeg` |
| User Guide (AR) | `Screenshots/wteUserGuideAR.jpeg` | `Screenshots/blkUserGuideAR.jpeg` |
| Splash | `Screenshots/Splash.jpeg` | — |

---

## 6.11 File Inventory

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

## 6.12 Summary

This chapter presented the mobile application layer of the Deaf-Mute Assistance Device. The app is designed around a **provider-based architecture** where four React Contexts manage theme, downloads, Bluetooth, and audio independently. The five screens each address a specific user task: configuring the system, transcribing speech, translating sign language, adjusting settings, and reading documentation.

Key design decisions include:
- **Four transcription modes** to handle cloud, local, and Pi microphone scenarios
- **Resumable model downloads** for large Whisper models over unreliable connections
- **Semantic color tokens** for consistent theming across light and dark modes
- **Subscriber-based audio pipeline** to avoid React re-render overhead on every audio frame
- **Custom native module** for speaker routing on Android
- **WebView-based MJPEG display** for continuous camera streaming

Each decision was made to address a specific constraint of the use case: low-cost hardware, unreliable network connectivity, offline operation, and the need for real-time feedback.
