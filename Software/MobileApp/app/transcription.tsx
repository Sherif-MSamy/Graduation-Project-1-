import React, { useState, useEffect, useRef, useMemo, useCallback } from "react";
import { StyleSheet, View, Text, Pressable, ScrollView, ActivityIndicator, Alert, LogBox } from "react-native";
import { useRouter, useFocusEffect } from "expo-router";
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
import { MicIcon, StopIcon, MicStartIcon, ClearIcon, BackIcon, SettingsIcon } from '@/components/Icons';
import { useAudioSource } from '../context/AudioSourceContext';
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

const METER_BARS = 16;

// ── Helpers ───────────────────────────────────────────────────────────

const langLabel = (code: string) => code === 'ar' ? 'Arabic' : 'English';

const micLabel = (source: string, status: string, url: string) => {
  if (source === 'pi_ws' && status === 'connected') {
    const host = url.replace(/^ws:\/\//, '').replace(/\/.*$/, '');
    return `PI-MICs (WS)`;
  }
  return 'Phone Mic';
};

const engineLabel = (remote: boolean, model: string) => {
  return remote ? `Remote Server` : `${model}`;
};

const statusColor = (colors: any, connected: boolean) =>
  connected ? colors.success : colors.textTertiary;

// ── MAIN COMPONENT ────────────────────────────────────────────────────

export default function Transcription() {
  const router = useRouter();
  const { colors } = useTheme();
  const styles = useMemo(() => getStyles(colors), [colors]);
  const { connectedDevice, sendData } = useBluetooth();
  const { micSource, piWsStatus, piWsUrl, onAudioData } = useAudioSource();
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
  const [sensitivity, setSensitivity] = useState(50);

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
  const sensitivityRef = useRef(50);

  const btUnsubRef = useRef<(() => void) | null>(null);
  const btFlushTimerRef = useRef<number | null>(null);
  const btBufferRef = useRef<Float32Array>(new Float32Array(0));
  const btTranscribingRef = useRef(false);
  const LOCAL_CHUNK_SEC = 1;
  const BT_SAMPLE_RATE = 16000;

  const btMeterLevelRef = useRef(0);
  const [meterBars, setMeterBars] = useState<number[]>(() => new Array(METER_BARS).fill(0));

  const piMicConnected = micSource === 'pi_ws' && piWsStatus === 'connected';
  const glassesConnected = !!connectedDevice;

  useFocusEffect(
    useCallback(() => {
      setupApp();
    }, [])
  );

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
    if (isRemote) checkServerReady();
  }, [isRemote, serverUrl]);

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

  // ── Live PI-MICs audio equalizer ────────────────────────────────────
  useEffect(() => {
    if (!piMicConnected) {
      setMeterBars(new Array(METER_BARS).fill(0));
      return;
    }
    btMeterLevelRef.current = 0;
    const unsub = onAudioData((pcm) => {
      let sumSq = 0;
      for (let i = 0; i < pcm.length; i++) { const v = pcm[i]; sumSq += v * v; }
      const rms = pcm.length ? Math.sqrt(sumSq / pcm.length) : 0;
      const norm = rms / 32768;
      const lvl = Math.min(1, Math.sqrt(norm) * 3.2);
      if (lvl > btMeterLevelRef.current) btMeterLevelRef.current = lvl;
    });
    const timer = setInterval(() => {
      setMeterBars((prev) => {
        const next = prev.slice(1);
        next.push(btMeterLevelRef.current);
        btMeterLevelRef.current *= 0.6;
        return next;
      });
    }, 70) as unknown as number;
    return () => {
      unsub();
      clearInterval(timer);
    };
  }, [piMicConnected, onAudioData]);

  const speakText = (text: string) => {
    Speech.stop();
    // Use a small timeout to ensure stop() completes before speak()
    setTimeout(() => {
      Speech.speak(text, { 
        language: selectedLanguage === 'ar' ? 'ar-SA' : 'en-US', 
        pitch: 1.0, 
        rate: 0.9 
      });
    }, 50);
  };

  const handleClear = () => {
    setMessages([]);
    setCurrentText("");
    lastFinalizedTextRef.current = "";
    sessionPrefixRef.current = "";
    lastSentTextRef.current = "";
    if (glassesConnected) {
      sendData("cmd:clear");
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

  const encodeWavPcm16 = (samples: Float32Array, sampleRate: number): Buffer => {
    const dataSize = samples.length * 2;
    const buf = Buffer.alloc(44 + dataSize);
    buf.write('RIFF', 0);
    buf.writeUInt32LE(36 + dataSize, 4);
    buf.write('WAVE', 8);
    buf.write('fmt ', 12);
    buf.writeUInt32LE(16, 16);
    buf.writeUInt16LE(1, 20);
    buf.writeUInt16LE(1, 22);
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

  const transcribeBtChunk = async (chunk: Float32Array) => {
    if (!whisperContextRef.current) return;
    if (btTranscribingRef.current) return;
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
      const sensVal = sensitivityRef.current;
      const peakThreshold = 0.02 - 0.000195 * sensVal;
      if (peak < peakThreshold) return;

      const gainCap = sensVal <= 50 ? 5 + (sensVal / 50) * 15 : 20 + ((sensVal - 50) / 50) * 30;
      const gain = Math.min(gainCap, 0.6 / peak);
      const boosted = new Float32Array(chunk.length);
      for (let i = 0; i < chunk.length; i++) {
        let s = chunk[i] * gain;
        if (s > 1) s = 1; else if (s < -1) s = -1;
        boosted[i] = s;
      }

      const FS = FileSystem;
      const dir = FS.cacheDirectory ?? FS.documentDirectory;
      if (!dir) return;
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
      const granted = await AudioModule.requestRecordingPermissionsAsync();
      if (!granted) {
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
        setStatus("Connecting...");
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

  const checkServerReady = () => {
    const url = serverUrl.trim();
    if (!url) { setStatus("No server URL"); return; }

    setStatus("Connecting...");
    setModelReady(false);

    const ws = new WebSocket(url);
    const timeout = setTimeout(() => {
      ws.close();
      setStatus("Server unreachable");
    }, 5000);

    ws.onopen = () => {
      clearTimeout(timeout);
      ws.close();
      setModelReady(true);
      setStatus("Ready");
    };

    ws.onerror = () => {
      clearTimeout(timeout);
      setStatus("Server unreachable");
    };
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
      /(\S)\1{3,}/,
    ];
    if (selectedLanguage === 'en') {
      noisePatterns.push(/^[^a-zA-Z]*$/);
    } else if (selectedLanguage === 'ar') {
      noisePatterns.push(/^[^a-zA-Z\u0600-\u06FF0-9]*$/);
    }
    
    if (noisePatterns.some(pattern => pattern.test(cleanText))) return;
    const minTextLen = sensitivityRef.current <= 25 ? 4 : sensitivityRef.current <= 50 ? 3 : sensitivityRef.current <= 75 ? 2 : 1;
    if (cleanText.trim().length < minTextLen) return;

    let delta = cleanText.startsWith(lastSentTextRef.current) ? cleanText.slice(lastSentTextRef.current.length) : " " + cleanText;

    if (delta.trim().length > 0) {
      setCurrentText(cleanText);
      if (glassesConnected) sendData(delta);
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
      const usePiMic = piMicConnected;
      if (!usePiMic) {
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
          let ws: WebSocket;
          try {
            ws = new WebSocket(trimmedUrl);
            wsRef.current = ws;
          } catch (createError: any) {
            Alert.alert("Connection Error", `Could not create WebSocket for ${trimmedUrl}: ${createError.message}`);
            setIsRecording(false);
            return;
          }

          ws.onopen = () => {
            ws.send(JSON.stringify({ type: "set_language", language: selectedLanguage }));
            ws.send(JSON.stringify({ type: "reset" }));

            try {
              if (usePiMic) {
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
                setStatus("Server Error");
              }
            } catch (parseError) { }
          };
          
          ws.onerror = (e: any) => { 
            const errorMsg = e.message || "Connection refused or server unreachable.";
            Alert.alert("Connection Error", `Failed to connect to ${trimmedUrl}.\n\n${errorMsg}`);
            setIsRecording(false); 
            stopRecordingSession(); 
          };
          
          ws.onclose = () => {
            setIsRecording(false);
          };
        } else if (usePiMic && whisperContextRef.current) {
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
             if (have < minSamples) return;
             if (btTranscribingRef.current) return;
             const chunk = btBufferRef.current;
             btBufferRef.current = new Float32Array(0);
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

  // ── Render ─────────────────────────────────────────────────────────

  return (
    <View style={styles.container}>
      {/* ── Header ───────────────────────────────────────────── */}
      <View style={styles.header}>
        <Pressable onPress={() => router.back()} style={styles.backButton}>
          <BackIcon width={22} height={22} color={colors.text} />
        </Pressable>
        <Text style={styles.headerTitle}>Voice Transcription</Text>
      </View>

      {/* ── Settings Info Bar ────────────────────────────────── */}
      <View style={styles.infoBar}>
        <View style={styles.infoRow}>
          <InfoChip
            label="Mic"
            value={micLabel(micSource, piWsStatus, piWsUrl)}
            color={piMicConnected ? colors.orange : colors.textSecondary}
            colors={colors}
          />
          <InfoChip
            label="Engine"
            value={engineLabel(isRemote, selectedModel)}
            color={colors.accent}
            colors={colors}
          />
          <InfoChip
            label="Lang"
            value={langLabel(selectedLanguage)}
            color={colors.success}
            colors={colors}
          />
        </View>
        <View style={styles.infoRow}>
          <InfoChip
            label="Glasses"
            value={glassesConnected ? "Connected" : "Not connected"}
            color={glassesConnected ? colors.success : colors.textTertiary}
            colors={colors}
          />
          <InfoChip
            label="Sensitivity"
            value={`${sensitivity}%`}
            color={colors.warning}
            colors={colors}
          />
          {isRemote && (
            <InfoChip
              label="Server"
              value={status === "Ready" ? "Online" : status === "Server unreachable" ? "Unreachable" : status === "Connecting..." ? "Connecting..." : status === "No server URL" ? "No URL" : status}
              color={status === "Ready" ? colors.success : status === "Connecting..." ? colors.warning : colors.error}
              colors={colors}
            />
          )}
        </View>
      </View>

      {/* ── Audio Meter ──────────────────────────────────────── */}
      {piMicConnected && (
        <View style={styles.meterContainer}>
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
                      opacity: active ? 0.5 + 0.5 * Math.min(1, v) : 1,
                    },
                  ]}
                />
              );
            })}
          </View>
          <Text style={styles.meterLabel}>PI-MICs audio</Text>
        </View>
      )}

      {/* ── Transcription Area ───────────────────────────────── */}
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
              <MicStartIcon width={48} height={48} color={colors.textTertiary} />
              <Text style={styles.emptyTitle}>Ready to transcribe</Text>
              <Text style={styles.emptySubtitle}>Tap the microphone button to start</Text>
              <View style={styles.emptyDetails}>
                <Text style={styles.emptyDetailText}>
                  Using {isRemote ? 'remote server' : `local model (${selectedModel})`}
                  {piMicConnected ? ' • PI-MICs audio' : ' • Phone mic'}
                </Text>
              </View>
            </View>
          )}

          {messages.map((msg, index) => (
            <View key={index} style={styles.messageCard}>
              <Text style={styles.messageText}>{msg}</Text>
              <Pressable
                style={({ pressed }) => [
                  styles.speakButton,
                  pressed && { opacity: 0.6, transform: [{ scale: 0.95 }] }
                ]}
                onPress={() => speakText(msg)}
                hitSlop={20}
              >
                <MicIcon width={14} height={18} color={colors.accent} />
              </Pressable>
            </View>
          ))}

          {currentText.length > 0 && (
            <View style={[styles.messageCard, styles.activeMessageCard]}>
              <Text style={[styles.messageText, styles.activeMessageText]}>{currentText}</Text>
              <View style={styles.activeIndicator}>
                <View style={styles.pulseDot} />
              </View>
            </View>
          )}
        </ScrollView>
      </View>

      {/* ── Footer ───────────────────────────────────────────── */}
      <View style={styles.footer}>
        <Pressable style={styles.footerButton} onPress={handleClear}>
          <ClearIcon width={22} height={22} color={colors.text} />
          <Text style={styles.footerButtonLabel}>Clear</Text>
        </Pressable>

        <View style={styles.recordSection}>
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
          <Text style={styles.recordLabel}>{isRecording ? 'Recording...' : 'Tap to speak'}</Text>
        </View>

        <Pressable style={styles.footerButton} onPress={() => router.push('/settings' as any)}>
          <SettingsIcon width={20} height={20} color={colors.text} />
          <Text style={styles.footerButtonLabel}>Settings</Text>
        </Pressable>
      </View>
    </View>
  );
}

// ── Info Chip Component ────────────────────────────────────────────

function InfoChip({ label, value, color, colors }: {
  label: string;
  value: string;
  color: string;
  colors: any;
}) {
  return (
    <View style={[infoChipStyles.chip, { backgroundColor: colors.shade, borderColor: colors.borderLight }]}>
      <Text style={[infoChipStyles.label, { color: colors.textTertiary }]}>{label}</Text>
      <View style={[infoChipStyles.dot, { backgroundColor: color }]} />
      <Text style={[infoChipStyles.value, { color }]} numberOfLines={1}>{value}</Text>
    </View>
  );
}

const infoChipStyles = StyleSheet.create({
  chip: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 10,
    borderWidth: 1,
    gap: 5,
  },
  label: {
    fontSize: 9,
    fontWeight: '800',
    letterSpacing: 0.5,
  },
  dot: {
    width: 5,
    height: 5,
    borderRadius: 2.5,
  },
  value: {
    fontSize: 11,
    fontWeight: '700',
    maxWidth: 90,
  },
});

// ── Styles ─────────────────────────────────────────────────────────

const getStyles = (colors: ReturnType<typeof useTheme>['colors']) => StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: colors.background,
    paddingTop: 60,
  },

  // Header
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 20,
    marginBottom: 12,
  },
  backButton: {
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: colors.card,
    justifyContent: 'center',
    alignItems: 'center',
    borderWidth: 1,
    borderColor: colors.border,
    marginRight: 12,
  },
  headerTitle: {
    fontSize: 20,
    fontWeight: '800',
    color: colors.text,
    flex: 1,
  },
  // Settings info bar
  infoBar: {
    paddingHorizontal: 20,
    marginBottom: 8,
    gap: 6,
  },
  infoRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 6,
  },

  // Audio meter
  meterContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 20,
    marginBottom: 8,
    gap: 10,
  },
  meterLabel: {
    fontSize: 10,
    fontWeight: '700',
    color: colors.orange,
    letterSpacing: 0.3,
  },
  meterBars: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'flex-end',
    height: 24,
    gap: 2,
  },
  meterBar: {
    flex: 1,
    borderRadius: 2,
    minHeight: 3,
  },

  // Content frame
  contentFrame: {
    flex: 1,
    marginHorizontal: 20,
    backgroundColor: colors.card,
    borderRadius: 24,
    borderWidth: 1,
    borderColor: colors.border,
    overflow: 'hidden',
    marginBottom: 12,
  },
  loaderContainer: {
    padding: 20,
    alignItems: 'center',
    justifyContent: 'center',
    flexDirection: 'row',
    gap: 12,
  },
  statusText: {
    color: colors.textSecondary,
    fontSize: 14,
    fontWeight: '600',
  },
  scrollView: {
    flex: 1,
  },
  scrollContent: {
    padding: 16,
    gap: 12,
    paddingBottom: 20,
  },

  // Empty state
  emptyPrompt: {
    marginTop: 60,
    alignItems: 'center',
    gap: 12,
  },
  emptyTitle: {
    fontSize: 20,
    fontWeight: '700',
    color: colors.text,
  },
  emptySubtitle: {
    fontSize: 14,
    fontWeight: '500',
    color: colors.textSecondary,
  },
  emptyDetails: {
    marginTop: 8,
    paddingHorizontal: 16,
    paddingVertical: 10,
    backgroundColor: colors.shade,
    borderRadius: 12,
  },
  emptyDetailText: {
    fontSize: 12,
    color: colors.textTertiary,
    fontWeight: '500',
    textAlign: 'center',
  },

  // Message cards
  messageCard: {
    width: '100%',
    backgroundColor: colors.shade,
    padding: 16,
    paddingBottom: 28,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: 'transparent',
    position: 'relative',
  },
  activeMessageCard: {
    backgroundColor: colors.card,
    borderColor: colors.accent,
    borderWidth: 1.5,
  },
  messageText: {
    fontSize: 16,
    fontWeight: '600',
    color: colors.text,
    lineHeight: 24,
  },
  activeMessageText: {
    color: colors.accent,
  },
  speakButton: {
    position: 'absolute',
    bottom: 8,
    right: 8,
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: colors.card,
    justifyContent: 'center',
    alignItems: 'center',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.1,
    shadowRadius: 2,
    elevation: 2,
    zIndex: 10,
  },
  activeIndicator: {
    position: 'absolute',
    bottom: 12,
    right: 12,
  },
  pulseDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
    backgroundColor: colors.accent,
  },

  // Footer
  footer: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 24,
    paddingBottom: 20,
    paddingTop: 8,
  },
  footerButton: {
    alignItems: 'center',
    gap: 4,
    width: 60,
  },
  footerButtonLabel: {
    fontSize: 11,
    fontWeight: '600',
    color: colors.textSecondary,
  },
  recordSection: {
    alignItems: 'center',
    gap: 6,
  },
  recordButton: {
    width: 64,
    height: 64,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: colors.card,
    borderRadius: 32,
    borderWidth: 2,
    borderColor: colors.border,
  },
  recordButtonActive: {
    borderColor: colors.error,
    backgroundColor: colors.deleteBg,
  },
  recordLabel: {
    fontSize: 11,
    fontWeight: '600',
    color: colors.textSecondary,
  },
});
