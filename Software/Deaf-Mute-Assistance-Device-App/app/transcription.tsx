import React, { useState, useEffect, useRef, useMemo } from "react";
import { StyleSheet, View, Text, Pressable, ScrollView, ActivityIndicator, Alert, LogBox } from "react-native";
import { useRouter } from "expo-router";
import AsyncStorage from '@react-native-async-storage/async-storage';

// --- IMPORTS ---
import * as FileSystem from 'expo-file-system/legacy';
import { AudioModule } from 'expo-audio';
import * as Speech from 'expo-speech';
// @ts-ignore
import * as WhisperRN from 'whisper.rn';
import LiveAudioStream from 'react-native-live-audio-stream';
import { Buffer } from 'buffer';

// --- CUSTOM COMPONENTS ---
import { MicIcon, WaveformIcon, StopIcon, MicStartIcon, ClearIcon, BackIcon } from '@/components/Icons';
import { useBluetooth } from '../context/BluetoothContext';
import { useTheme } from '../context/ThemeContext';

// Define types for WhisperRN
interface WhisperContext {
  transcribeRealtime: (options: any) => Promise<{
    stop: () => Promise<void>;
    subscribe: (callback: (event: any) => void) => void;
  }>;
}

interface RealtimeTranscriberInstance {
  start: () => Promise<void>;
  stop: () => Promise<void>;
  release: () => Promise<void>;
  on: (event: string, callback: (data: any) => void) => void;
}

const { initWhisper, RealtimeTranscriber } = WhisperRN as {
  initWhisper: (options: { filePath: string }) => Promise<WhisperContext>;
  RealtimeTranscriber: new (options: any) => RealtimeTranscriberInstance;
};

// --- SILENCE LOGS ---
LogBox.ignoreLogs(['transcribeRealtime', 'Falling back', 'statusBarTranslucent']);
const originalWarn = console.warn;
console.warn = (...args) => {
  const log = args.join(' ');
  if (log.includes('transcribeRealtime') || log.includes('statusBarTranslucent')) return;
  originalWarn(...args);
};

// Live BT-audio level meter (equalizer) configuration.
const METER_BARS = 16;

// --- MAIN COMPONENT ---

export default function Transcription() {
  const router = useRouter();
  const { colors } = useTheme();
  const styles = useMemo(() => getStyles(colors), [colors]);
  const { connectedDevice, sendData, audioDevice, onAudioData } = useBluetooth();
  const [modelReady, setModelReady] = useState(false);
  const [modelPath, setModelPath] = useState<string | null>(null);
  const [selectedLanguage, setSelectedLanguage] = useState('en');
  const [selectedModel, setSelectedModel] = useState('tiny.en');
  const [isRemote, setIsRemote] = useState(false);
  const [serverUrl, setServerUrl] = useState('ws://192.168.1.100:3000/ws');
  const [messages, setMessages] = useState<string[]>([]);
  const [currentText, setCurrentText] = useState("");
  const [isRecording, setIsRecording] = useState(false);
  const [status, setStatus] = useState("Initializing...");

  const realtimeRef = useRef<RealtimeTranscriberInstance | null>(null);
  const stopLegacyRef = useRef<(() => Promise<void>) | null>(null);
  const whisperContextRef = useRef<WhisperContext | null>(null);
  const scrollViewRef = useRef<ScrollView>(null);
  const wsRef = useRef<WebSocket | null>(null);
  
  const lastSentTextRef = useRef("");
  const currentTextRef = useRef("");
  const silenceTimerRef = useRef<number | null>(null);
  const lastFinalizedTextRef = useRef("");
  const sessionPrefixRef = useRef("");
  const [sensitivity, setSensitivity] = useState(50);
  const sensitivityRef = useRef(50);

  // Bluetooth-audio routing: when the glasses are streaming PCM over RFCOMM
  // we use that instead of the phone microphone. The local path buffers
  // ~LOCAL_CHUNK_SEC of audio per call to whisper.rn's transcribe().
  const btUnsubRef = useRef<(() => void) | null>(null);
  const btFlushTimerRef = useRef<number | null>(null);
  const btBufferRef = useRef<Float32Array>(new Float32Array(0));
  const btTranscribingRef = useRef(false);
  const LOCAL_CHUNK_SEC = 1;
  const BT_SAMPLE_RATE = 16000;

  // Live audio-level meter state (driven by the incoming BT PCM stream).
  const btMeterLevelRef = useRef(0);
  const [meterBars, setMeterBars] = useState<number[]>(() => new Array(METER_BARS).fill(0));

  useEffect(() => {
    setupApp();
    return () => {
      stopRecordingSession();
      LiveAudioStream.stop();
      if (silenceTimerRef.current) clearTimeout(silenceTimerRef.current);
      Speech.stop();
    };
  }, []);

  useEffect(() => {
    if (modelReady && !isRecording && messages.length === 0 && currentText === "") {
      toggleRecording();
    }
  }, [modelReady]);

  useEffect(() => {
    currentTextRef.current = currentText;
    scrollViewRef.current?.scrollToEnd({ animated: true });
  }, [messages, currentText]);

  useEffect(() => {
    sensitivityRef.current = sensitivity;
  }, [sensitivity]);

  // ── Live BT audio equalizer ────────────────────────────────────────────────
  // Active whenever the glasses are connected — independent of recording — so
  // it visually confirms the audio stream is arriving and how loud it is.
  // Each incoming PCM chunk updates a peak level; a timer shifts that level
  // into a scrolling bar history and decays it so the bars fall when quiet.
  useEffect(() => {
    if (!audioDevice) {
      setMeterBars(new Array(METER_BARS).fill(0));
      return;
    }
    btMeterLevelRef.current = 0;
    const unsub = onAudioData((pcm) => {
      let sumSq = 0;
      for (let i = 0; i < pcm.length; i++) { const v = pcm[i]; sumSq += v * v; }
      const rms = pcm.length ? Math.sqrt(sumSq / pcm.length) : 0;
      const norm = rms / 32768;                          // 0..1
      const lvl = Math.min(1, Math.sqrt(norm) * 3.2);    // perceptual-ish scaling
      if (lvl > btMeterLevelRef.current) btMeterLevelRef.current = lvl;  // fast attack
    });
    const timer = setInterval(() => {
      setMeterBars((prev) => {
        const next = prev.slice(1);
        next.push(btMeterLevelRef.current);
        btMeterLevelRef.current *= 0.6;                  // decay toward 0 when quiet
        return next;
      });
    }, 70) as unknown as number;
    return () => {
      unsub();
      clearInterval(timer);
    };
  }, [audioDevice, onAudioData]);

  const speakText = (text: string) => {
    Speech.stop(); 
    Speech.speak(text, { language: selectedLanguage === 'ar' ? 'ar-SA' : 'en-US', pitch: 1.0, rate: 0.9 });
  };

  const handleKeyboardPress = () => {
    setMessages([]);
    setCurrentText("");
    lastFinalizedTextRef.current = "";
    sessionPrefixRef.current = "";
    lastSentTextRef.current = "";
    if (connectedDevice) {
      sendData("cmd:clear"); // Send command to clear glasses LCD
    }
  };

  const stopRecordingSession = async () => {
    try {
      if (btUnsubRef.current) { btUnsubRef.current(); btUnsubRef.current = null; }
      if (btFlushTimerRef.current) {
        clearInterval(btFlushTimerRef.current);
        btFlushTimerRef.current = null;
      }
      btBufferRef.current = new Float32Array(0);
      btTranscribingRef.current = false;
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
      LiveAudioStream.stop();
      if (realtimeRef.current) {
        await realtimeRef.current.stop();
        await realtimeRef.current.release();
        realtimeRef.current = null;
      }
      if (stopLegacyRef.current) {
        await stopLegacyRef.current();
        stopLegacyRef.current = null;
      }
    } catch (e) { }
  };

  // 44-byte WAV header + interleaved PCM16 for whisper.rn's transcribe().
  const encodeWavPcm16 = (samples: Float32Array, sampleRate: number): Buffer => {
    const dataSize = samples.length * 2;
    const buf = Buffer.alloc(44 + dataSize);
    buf.write('RIFF', 0);
    buf.writeUInt32LE(36 + dataSize, 4);
    buf.write('WAVE', 8);
    buf.write('fmt ', 12);
    buf.writeUInt32LE(16, 16);
    buf.writeUInt16LE(1, 20);            // PCM
    buf.writeUInt16LE(1, 22);            // mono
    buf.writeUInt32LE(sampleRate, 24);
    buf.writeUInt32LE(sampleRate * 2, 28);
    buf.writeUInt16LE(2, 32);
    buf.writeUInt16LE(16, 34);
    buf.write('data', 36);
    buf.writeUInt32LE(dataSize, 40);
    for (let i = 0; i < samples.length; i++) {
      const s = Math.max(-1, Math.min(1, samples[i]));
      buf.writeInt16LE(s < 0 ? Math.round(s * 0x8000) : Math.round(s * 0x7fff), 44 + i * 2);
    }
    return buf;
  };

  // Save a buffered chunk, transcribe it via whisper.rn, hand result to the
  // normal handleNewTranscription path. Inflight guard avoids overlapping jobs.
  //
  // The BT mic audio is far-field and quiet (~ -40 dBFS), so we auto-gain each
  // chunk up to a healthy level before Whisper sees it.  Near-silent chunks are
  // skipped so the noise floor isn't amplified into hallucinated words.
  const transcribeBtChunk = async (chunk: Float32Array) => {
    console.log(`[BT-WHISPER] enter: samples=${chunk.length} hasCtx=${!!whisperContextRef.current} busy=${btTranscribingRef.current}`);
    if (!whisperContextRef.current) { console.log('[BT-WHISPER] abort: no whisper context'); return; }
    if (btTranscribingRef.current) { console.log('[BT-WHISPER] abort: previous job still running'); return; }
    btTranscribingRef.current = true;

    let sumSq = 0, peak = 0;
    for (let i = 0; i < chunk.length; i++) {
      const v = chunk[i];
      sumSq += v * v;
      const a = v < 0 ? -v : v;
      if (a > peak) peak = a;
    }
    const rms = Math.sqrt(sumSq / Math.max(1, chunk.length));

    let path: string | null = null;
    try {
      // Sensitivity-adjusted noise floor threshold.
      const sensVal = sensitivityRef.current;
      const peakThreshold = 0.02 - 0.000195 * sensVal;
      if (peak < peakThreshold) {
        console.log(`[BT-WHISPER] skip near-silent chunk (peak=${peak.toFixed(4)} rms=${rms.toFixed(4)} threshold=${peakThreshold.toFixed(4)})`);
        return;
      }

      // Sensitivity-adjusted auto-gain cap.
      const gainCap = sensVal <= 50 ? 5 + (sensVal / 50) * 15 : 20 + ((sensVal - 50) / 50) * 30;
      const gain = Math.min(gainCap, 0.6 / peak);
      const boosted = new Float32Array(chunk.length);
      for (let i = 0; i < chunk.length; i++) {
        let s = chunk[i] * gain;
        if (s > 1) s = 1; else if (s < -1) s = -1;
        boosted[i] = s;
      }

      console.log(
        `[BT-WHISPER] transcribing ${chunk.length} samples ` +
        `(${(chunk.length / BT_SAMPLE_RATE).toFixed(1)}s) rms=${rms.toFixed(4)} ` +
        `peak=${peak.toFixed(4)} gain=${gain.toFixed(1)}x`
      );

      const FS = FileSystem;
      const dir = FS.cacheDirectory ?? FS.documentDirectory;
      if (!dir) { console.log('[BT-WHISPER] abort: no cache/document directory'); return; }
      path = `${dir}bt-chunk-${Date.now()}.wav`;
      const wav = encodeWavPcm16(boosted, BT_SAMPLE_RATE);
      await FS.writeAsStringAsync(path, wav.toString('base64'), {
        encoding: FS.EncodingType.Base64,
      });
      const fsPath = path.replace(/^file:\/\//, '');
      const job: any = (whisperContextRef.current as any).transcribe(fsPath, {
        language: selectedLanguage,
        beamSize: 1,
      });
      const result = await (job?.promise ?? job);
      const text = (result?.result ?? '').toString().trim();
      console.log(`[BT-WHISPER] result="${text}"`);
      if (text) handleNewTranscription(text);
    } catch (e) {
      console.warn('[BT-WHISPER] transcribe error:', e);
    } finally {
      btTranscribingRef.current = false;
      if (path) {
        try { await FileSystem.deleteAsync(path, { idempotent: true }); } catch {}
      }
    }
  };

  const requestMicrophonePermission = async () => {
    try {
      const status = await AudioModule.requestRecordingPermissionsAsync();
      if (!status.granted) {
        Alert.alert("Permission Required", "Go to Settings > Apps and enable Microphone access.");
        return false;
      }
      return true;
    } catch (error) { return false; }
  };

  const setupApp = async () => {
    try {
      const lang = await AsyncStorage.getItem('language');
      const model = await AsyncStorage.getItem('model');
      const remote = await AsyncStorage.getItem('isRemote');
      const savedServerUrl = await AsyncStorage.getItem('serverUrl');
      const sens = await AsyncStorage.getItem('sensitivity');

      if (lang) setSelectedLanguage(lang);
      if (remote) setIsRemote(remote === 'true');
      if (sens) { setSensitivity(Number(sens)); sensitivityRef.current = Number(sens); }
      
      if (savedServerUrl) {
        setServerUrl(savedServerUrl);
      } else {
        const savedIp = await AsyncStorage.getItem('serverIp') || '192.168.1.100';
        const savedPort = await AsyncStorage.getItem('serverPort') || '3000';
        setServerUrl(`ws://${savedIp}:${savedPort}/ws`);
      }
      
      const defaultModel = remote === 'true' ? 'small' : 'tiny.en';
      if (model) setSelectedModel(model);
      else setSelectedModel(defaultModel);
      
      if (remote === 'true') {
        setModelReady(true);
        setStatus("Remote Ready");
      } else {
        await setupModel(model || 'tiny.en');
      }
    } catch (e) {
      console.error("Setup error:", e);
      setStatus("Error loading settings");
    }
  };

  const setupModel = async (modelId: string) => {
    setStatus("Checking Model...");
    const FS = FileSystem;
    if (!FS.documentDirectory) return;
    const fileDir = FS.documentDirectory + 'whisper-models/';
    const fileUri = fileDir + `ggml-${modelId}.bin`;
    
    try {
      const dirInfo = await FS.getInfoAsync(fileDir);
      if (!dirInfo.exists) await FS.makeDirectoryAsync(fileDir);
      const fileInfo = await FS.getInfoAsync(fileUri);
      if (!fileInfo.exists) {
        setStatus("Downloading Model...");
        const url = `https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-${modelId}.bin`;
        await FS.downloadAsync(url, fileUri);
      }
      setModelPath(fileUri);
      setStatus("Loading Core...");
      if (initWhisper) {
        whisperContextRef.current = await initWhisper({ filePath: fileUri });
        setModelReady(true);
        setStatus("Ready");
      }
    } catch (error) { setStatus("Error loading model"); }
  };

  const handleNewTranscription = (text: string) => {
    if (!text) return;
    if (lastSentTextRef.current === "" && sessionPrefixRef.current === "" && lastFinalizedTextRef.current !== "") {
       const trimmedText = text.trim().toLowerCase();
       const trimmedFinalized = lastFinalizedTextRef.current.trim().toLowerCase();
       if (trimmedText.startsWith(trimmedFinalized)) {
          sessionPrefixRef.current = text.slice(0, lastFinalizedTextRef.current.length);
       }
    }
    let cleanText = text;
    if (sessionPrefixRef.current && text.startsWith(sessionPrefixRef.current)) {
       cleanText = text.slice(sessionPrefixRef.current.length);
    }
    if (!cleanText || cleanText === lastSentTextRef.current) return;
    const noisePatterns = [
      /\[BLANK_AUDIO\]/i, /\[music\]/i, /\[silence\]/i, /\[noise\]/i, /\(music\)/i, /\[SOUND]/i,
      /^[a-zA-Z]{1,2}$/, /^[bcdfghjklmnpqrstvwxz]{2,}$/i, /^[aeiou]{2,}$/i,
      /\b(mmm|hmm|uhh|ahh|umm|er|eh)\b/i, /^(OK|ok|Okay|yeah|yes|no)$/i,
      /^[^a-zA-Z]*$/, /(\S)\1{3,}/,
    ];
    if (noisePatterns.some(pattern => pattern.test(cleanText))) return;
    const minTextLen = sensitivityRef.current <= 25 ? 4 : sensitivityRef.current <= 50 ? 3 : sensitivityRef.current <= 75 ? 2 : 1;
    if (cleanText.trim().length < minTextLen) return;

    let delta = cleanText.startsWith(lastSentTextRef.current) ? cleanText.slice(lastSentTextRef.current.length) : " " + cleanText;

    if (delta.trim().length > 0) {
      setCurrentText(cleanText);
      if (connectedDevice) sendData(delta);
      lastSentTextRef.current = cleanText;

      if (silenceTimerRef.current) clearTimeout(silenceTimerRef.current);
      silenceTimerRef.current = setTimeout(async () => {
        if (currentTextRef.current.trim().length > 0) {
          setMessages(prev => [...prev, currentTextRef.current]);
          lastFinalizedTextRef.current = currentTextRef.current;
          setCurrentText(""); lastSentTextRef.current = ""; sessionPrefixRef.current = "";
          if (isRemote) {
            if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) wsRef.current.send(JSON.stringify({ type: "reset" }));
          } else {
            await stopRecordingSession();
            setIsRecording(false);
            setTimeout(() => { toggleRecording(); }, 300);
          }
        }
      }, 1000) as unknown as number;
    }
  };

  const toggleRecording = async () => {
    if (!modelReady) return;
    if (isRecording) {
      await stopRecordingSession();
      setIsRecording(false);
      if (currentText.trim().length > 0) {
        setMessages(prev => [...prev, currentText]);
        lastFinalizedTextRef.current = currentText;
        setCurrentText(""); lastSentTextRef.current = ""; sessionPrefixRef.current = "";
      }
    } else {
      const useBtAudio = !!audioDevice;
      console.log(
        `[REC] start: isRemote=${isRemote} useBtAudio=${useBtAudio} ` +
        `hasWhisper=${!!whisperContextRef.current} hasRealtime=${!!RealtimeTranscriber} modelPath=${!!modelPath}`
      );
      if (!useBtAudio) {
        const hasPermission = await requestMicrophonePermission();
        if (!hasPermission) return;
      }
      setIsRecording(true);
      setCurrentText(""); lastSentTextRef.current = ""; sessionPrefixRef.current = "";
      try {
        if (isRemote) {
          if (!serverUrl) { 
            Alert.alert("Error", "Server URL is not configured");
            setIsRecording(false); 
            return; 
          }
          const trimmedUrl = serverUrl.trim();
          console.log("Connecting to WebSocket:", trimmedUrl);
          let ws: WebSocket;
          try {
            ws = new WebSocket(trimmedUrl);
            wsRef.current = ws;
          } catch (createError: any) {
            console.error("WebSocket Constructor Error:", createError);
            Alert.alert("Connection Error", `Could not create WebSocket for ${trimmedUrl}: ${createError.message}`);
            setIsRecording(false);
            return;
          }

          ws.onopen = () => {
            console.log("WebSocket Connected");
            ws.send(JSON.stringify({ type: "set_language", language: selectedLanguage }));
            ws.send(JSON.stringify({ type: "reset" }));

            try {
              if (useBtAudio) {
                btUnsubRef.current = onAudioData((pcm) => {
                  if (ws && ws.readyState === WebSocket.OPEN) {
                    ws.send(pcm.buffer.slice(pcm.byteOffset, pcm.byteOffset + pcm.byteLength));
                  }
                });
              } else {
                LiveAudioStream.init({ sampleRate: 16000, channels: 1, bitsPerSample: 16, audioSource: 6, bufferSize: 4096, wavFile: "" });
                LiveAudioStream.on('data', (d) => {
                  if (ws && ws.readyState === WebSocket.OPEN) {
                    const b = Buffer.from(d, 'base64');
                    ws.send(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength));
                  }
                });
                LiveAudioStream.start();
              }
            } catch (audioError: any) {
              console.error("Audio initialization error:", audioError);
              Alert.alert("Audio Error", "Failed to start audio streaming.");
            }
          };
          
          ws.onmessage = (e) => {
            try {
              const data = JSON.parse(e.data);
              if (data.type === "partial" || data.type === "final") handleNewTranscription(data.text);
              else if (data.type === "download_start") setStatus(`Downloading ${data.model}...`);
              else if (data.type === "download_progress") setStatus(`Downloading ${data.model}: ${Math.round(data.progress)}%`);
              else if (data.type === "download_complete") setStatus(`Model ready.`);
              else if (data.type === "switching_model") setStatus(`Switching to ${data.model}...`);
              else if (data.type === "switched_model") setStatus(`Ready (Remote: ${data.model})`);
              else if (data.type === "error") {
                console.error("Server Error:", data.message);
                setStatus("Server Error");
              }
            } catch (parseError) {
              console.error("Message parse error:", parseError);
            }
          };
          
          ws.onerror = (e: any) => { 
            console.error("WebSocket Error Object:", e);
            const errorMsg = e.message || "Connection refused or server unreachable.";
            Alert.alert("Connection Error", `Failed to connect to ${trimmedUrl}.\n\nReason: ${errorMsg}\n\nCheck if the server is running on the correct IP and port.`);
            setIsRecording(false); 
            stopRecordingSession(); 
          };
          
          ws.onclose = (e) => {
            console.log("WebSocket Closed:", e.code, e.reason);
            setIsRecording(false);
          };
        } else if (useBtAudio && whisperContextRef.current) {
           btBufferRef.current = new Float32Array(0);
           btUnsubRef.current = onAudioData((pcm) => {
             const fl = new Float32Array(pcm.length);
             for (let i = 0; i < pcm.length; i++) fl[i] = pcm[i] / 32768.0;
             const merged = new Float32Array(btBufferRef.current.length + fl.length);
             merged.set(btBufferRef.current, 0);
             merged.set(fl, btBufferRef.current.length);
             btBufferRef.current = merged;
           });
           btFlushTimerRef.current = setInterval(() => {
             const minSamples = BT_SAMPLE_RATE * LOCAL_CHUNK_SEC;
             const have = btBufferRef.current.length;
             console.log(`[BT-FLUSH] buffer=${have}/${minSamples} transcribing=${btTranscribingRef.current}`);
             if (have < minSamples) return;
             if (btTranscribingRef.current) return;
             const chunk = btBufferRef.current;
             btBufferRef.current = new Float32Array(0);
             console.log(`[BT-WHISPER] buffer full (${chunk.length} samples) → invoking transcribe`);
             void transcribeBtChunk(chunk);
           }, 500) as unknown as number;
        } else if (RealtimeTranscriber) {
           const realtime = new RealtimeTranscriber({
             filePath: modelPath!, language: selectedLanguage, maxLen: 1, beamSize: 1, realtimeAudioSec: 60,
              vad: { enable: true, lowThreshold: Math.max(0.1, 0.9 - sensitivityRef.current * 0.007), minSpeechDurationMs: 100 }
           });
           realtime.on('transcribe', (data: any) => { if (data?.result) handleNewTranscription(data.result); });
           await realtime.start();
           realtimeRef.current = realtime;
        } else if (whisperContextRef.current) {
           const options: any = {
             language: selectedLanguage, maxLen: 1, beamSize: 1, realtimeAudioSec: 60, audioSessionOnStart: true, 
           };
           const { stop, subscribe } = await whisperContextRef.current.transcribeRealtime(options);
           stopLegacyRef.current = stop;
           subscribe((event: any) => { if (event.data?.result) handleNewTranscription(event.data.result); });
        }
      } catch (e) { 
        setIsRecording(false);
        const errStr = String(e);
        if (errStr.includes("-100")) {
           Alert.alert("Microphone Error", "Initialization failed (State: -100). This often happens if the microphone is busy. Restart the app.");
        } else {
           Alert.alert("Error", "Could not start recording. " + errStr);
        }
      }
    }
  };

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Pressable onPress={() => router.back()} style={styles.backButton}>
          <BackIcon width={22} height={22} color={colors.text} />
        </Pressable>
        <Text style={styles.headerTitle}>Transcription</Text>
        <View style={styles.headerBadges}>
          {isRemote && (
            <View style={[styles.statusBadge, { backgroundColor: colors.statusBlue }]}>
              <View style={[styles.statusDot, { backgroundColor: colors.accent }]} />
              <Text style={[styles.statusBadgeText, { color: colors.accent }]}>Remote</Text>
            </View>
          )}
          {connectedDevice && (
            <View style={[styles.statusBadge, { backgroundColor: colors.statusGreen }]}>
              <View style={[styles.statusDot, { backgroundColor: colors.success }]} />
              <Text style={[styles.statusBadgeText, { color: colors.success }]}>CONNECTED</Text>
            </View>
          )}
          {audioDevice && (
            <View style={[styles.statusBadge, { backgroundColor: colors.statusOrange }]}>
              <View style={[styles.statusDot, { backgroundColor: colors.orange }]} />
              <Text style={[styles.statusBadgeText, { color: colors.orange }]}>BT MIC</Text>
            </View>
          )}
        </View>
      </View>

      {audioDevice && (
        <View style={styles.meterContainer}>
          <Text style={styles.meterLabel}>BT AUDIO</Text>
          <View style={styles.meterBars}>
            {meterBars.map((v, i) => {
              const active = v > 0.04;
              return (
                <View
                  key={i}
                  style={[
                    styles.meterBar,
                    {
                      height: 4 + Math.round(v * 26),
                      backgroundColor: active ? colors.orange : colors.meterBar,
                      opacity: active ? 0.45 + 0.55 * Math.min(1, v) : 1,
                    },
                  ]}
                />
              );
            })}
          </View>
        </View>
      )}

      <View style={styles.contentFrame}>
        {!modelReady && (
          <View style={styles.loaderContainer}>
            <ActivityIndicator color={colors.accent} />
            <Text style={styles.statusText}>{status}</Text>
          </View>
        )}

        <ScrollView 
          ref={scrollViewRef}
          style={styles.scrollView} 
          contentContainerStyle={styles.scrollContent}
          showsVerticalScrollIndicator={false}
        >
          {messages.length === 0 && currentText === "" && modelReady && (
            <View style={styles.emptyPrompt}>
              <Text style={styles.emptyPromptText}>Awaiting voice input...</Text>
              <Text style={styles.emptyPromptSub}>Hardware bridge is active.</Text>
            </View>
          )}

          {messages.map((msg, index) => (
            <View key={index} style={styles.messageCard}>
              <Text style={styles.messageText}>{msg}</Text>
              <Pressable 
                style={styles.speakButton}
                onPress={() => speakText(msg)}
                hitSlop={15}
              >
                <MicIcon width={12} height={16} color={colors.accent} />
              </Pressable>
            </View>
          ))}

          {currentText.length > 0 && (
            <View style={[styles.messageCard, styles.activeMessageCard]}>
              <Text style={[styles.messageText, styles.activeMessageText]}>{currentText}</Text>
              <View style={styles.activeIndicator}>
                <ActivityIndicator size="small" color={colors.accent} />
              </View>
            </View>
          )}
        </ScrollView>
      </View>

      <View style={styles.footer}>
          <Pressable style={styles.footerIconButton} onPress={handleKeyboardPress}>
             <ClearIcon width={24} height={24} color={colors.text} />
          </Pressable>
          <View style={styles.waveformContainer}>
             <WaveformIcon color={isRecording ? colors.error : colors.accent} />
          </View>
          <Pressable 
            style={[styles.recordButton, isRecording && styles.recordButtonActive]} 
            onPress={toggleRecording}
            disabled={!modelReady}
          >
            {isRecording ? (
              <StopIcon width={28} height={28} color={colors.error} />
            ) : (
              <MicStartIcon width={28} height={28} color={!modelReady ? colors.inactive : colors.accent} />
            )}
          </Pressable>
      </View>
    </View>
  );
}

const getStyles = (colors: ReturnType<typeof useTheme>['colors']) => StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background, paddingTop: 60 },
  header: { flexDirection: 'row', alignItems: 'center', paddingHorizontal: 24, marginBottom: 20, width: '100%' },
  backButton: { width: 40, height: 40, borderRadius: 20, backgroundColor: colors.card, justifyContent: 'center', alignItems: 'center', borderWidth: 1, borderColor: colors.border, marginRight: 16 },
  headerTitle: { fontSize: 24, fontWeight: "800", color: colors.text },
  headerBadges: { flexDirection: 'row', marginLeft: 'auto', gap: 8 },
  statusBadge: { flexDirection: 'row', alignItems: 'center', paddingHorizontal: 10, paddingVertical: 6, borderRadius: 20, gap: 6 },
  statusDot: { width: 6, height: 6, borderRadius: 3 },
  statusBadgeText: { fontSize: 11, fontWeight: '800', textTransform: 'uppercase' },
  meterContainer: { flexDirection: 'row', alignItems: 'center', paddingHorizontal: 24, marginBottom: 16, gap: 12 },
  meterLabel: { fontSize: 10, fontWeight: '800', color: colors.orange, letterSpacing: 0.5, width: 56 },
  meterBars: { flex: 1, flexDirection: 'row', alignItems: 'flex-end', height: 32, gap: 3 },
  meterBar: { flex: 1, borderRadius: 2, minHeight: 4 },
  contentFrame: { flex: 1, width: "100%", backgroundColor: colors.card, borderTopLeftRadius: 32, borderTopRightRadius: 32, borderWidth: 1, borderColor: colors.border, overflow: 'hidden' },
  loaderContainer: { padding: 20, alignItems: 'center', justifyContent: 'center', flexDirection: 'row', gap: 12, borderBottomWidth: 1, borderBottomColor: colors.divider },
  statusText: { color: colors.textSecondary, fontSize: 14, fontWeight: '600' },
  scrollView: { flex: 1 },
  scrollContent: { padding: 24, gap: 16, paddingBottom: 40 },
  emptyPrompt: { marginTop: 60, alignItems: 'center', gap: 8 },
  emptyPromptText: { fontSize: 18, fontWeight: '700', color: colors.textTertiary },
  emptyPromptSub: { fontSize: 14, fontWeight: '500', color: colors.inactive },
  messageCard: { width: "100%", backgroundColor: colors.shade, padding: 18, paddingBottom: 30, borderRadius: 20, borderWidth: 1, borderColor: 'transparent', position: 'relative' },
  activeMessageCard: { backgroundColor: colors.card, borderColor: colors.accent, borderWidth: 1.5 },
  messageText: { fontSize: 16, fontWeight: "600", color: colors.text, lineHeight: 24 },
  activeMessageText: { color: colors.accent },
  speakButton: { position: 'absolute', bottom: 12, right: 12, width: 32, height: 32, borderRadius: 16, backgroundColor: colors.card, justifyContent: 'center', alignItems: 'center', shadowColor: "#000", shadowOffset: { width: 0, height: 1 }, shadowOpacity: 0.1, shadowRadius: 2, elevation: 2 },
  activeIndicator: { position: 'absolute', bottom: 12, right: 12 },
  footer: { width: "100%", height: 100, backgroundColor: colors.card, borderTopWidth: 1, borderTopColor: colors.border, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', paddingHorizontal: 24, paddingBottom: 20 },
  footerIconButton: { width: 54, height: 54, justifyContent: 'center', alignItems: 'center', backgroundColor: colors.shade, borderRadius: 27 },
  recordButton: { width: 64, height: 64, justifyContent: 'center', alignItems: 'center', backgroundColor: colors.shade, borderRadius: 32, borderWidth: 1, borderColor: colors.border },
  recordButtonActive: { borderColor: colors.error, backgroundColor: colors.deleteBg },
  waveformContainer: { flex: 1, height: 54, justifyContent: 'center', alignItems: 'center', paddingHorizontal: 20 }
});
