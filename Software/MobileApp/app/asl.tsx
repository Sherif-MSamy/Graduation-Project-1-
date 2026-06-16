import { useMemo, useState, useEffect, useRef, useCallback } from 'react';
import {
  View,
  Text,
  StyleSheet,
  Pressable,
  TextInput,
  ActivityIndicator,
  ScrollView,
  KeyboardAvoidingView,
  Platform,
} from 'react-native';
import { WebView } from 'react-native-webview';
import { useRouter } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { useTheme } from '../context/ThemeContext';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { Audio } from 'expo-av';
import * as FileSystem from 'expo-file-system/legacy';
import { forceSpeaker } from '../modules/force-speaker/src/ForceSpeaker';

type Prediction = {
  type: 'prediction';
  letter: string;
  letter_en: string;
  confidence: number;
  buffer?: string[];
  buffer_updated?: boolean;
  timestamp: number;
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

type SentenceUpdated = {
  type: 'sentence_updated';
  sentence: string[];
};

type BufferCleared = { type: 'buffer_cleared' };

type WsMessage = Prediction | WordSuggestion | NoHand | SentenceUpdated | BufferCleared;

const ASL_IP_KEY = 'aslServerIp';
const ASL_PORT_KEY = 'aslServerPort';
const ASL_CAM_IP_KEY = 'aslCamIp';
const ASL_CAM_PORT_KEY = 'aslCamPort';
const ASL_MODEL_KEY = 'aslGeminiModel';

const GEMINI_MODELS = [
  { id: 'gemini-2.5-flash', label: '2.5 Flash' },
  { id: 'gemini-2.0-flash', label: '2.0 Flash' },
  { id: 'gemini-1.5-flash', label: '1.5 Flash' },
  { id: 'disabled', label: 'Disabled' },
] as const;

export default function AslScreen() {
  const router = useRouter();
  const { colors } = useTheme();
  const styles = useMemo(() => getStyles(colors), [colors]);

  const [loading, setLoading] = useState(true);
  const [connected, setConnected] = useState(false);
  const [streaming, setStreaming] = useState(false);

  const [serverIp, setServerIp] = useState('');
  const [port, setPort] = useState('8001');
  const [camIp, setCamIp] = useState('');
  const [camPort, setCamPort] = useState('5000');

  const [currentLetter, setCurrentLetter] = useState('');
  const [currentLetterEn, setCurrentLetterEn] = useState('');
  const [currentConfidence, setCurrentConfidence] = useState(0);
  const [buffer, setBuffer] = useState<string[]>([]);
  const [wordSuggestion, setWordSuggestion] = useState<WordSuggestion | null>(null);
  const [sentence, setSentence] = useState<string[]>([]);
  const [noHand, setNoHand] = useState<NoHand | null>(null);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [geminiModel, setGeminiModel] = useState('gemini-2.5-flash');
  const [streamRotation, setStreamRotation] = useState(0);

  const wsRef = useRef<WebSocket | null>(null);
  const mjpegUrlRef = useRef('');
  const retryDelayRef = useRef(1000);
  const retryTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const soundRef = useRef<Audio.Sound | null>(null);
  const geminiModelRef = useRef(geminiModel);
  useEffect(() => { geminiModelRef.current = geminiModel; }, [geminiModel]);

  const playBase64Audio = useCallback(async (base64: string) => {
    if (!base64) return;
    try {
      setIsSpeaking(true);
      await Audio.setAudioModeAsync({
        allowsRecordingIOS: false,
        playsInSilentModeIOS: true,
        staysActiveInBackground: false,
        shouldDuckAndroid: false,
        playThroughEarpieceAndroid: false,
      });
      if (soundRef.current) {
        await soundRef.current.unloadAsync();
        soundRef.current = null;
      }
      const fileUri = FileSystem.cacheDirectory + 'speak_' + Date.now() + '.mp3';
      await FileSystem.writeAsStringAsync(fileUri, base64, {
        encoding: FileSystem.EncodingType.Base64,
      });
      const { sound } = await Audio.Sound.createAsync(
        { uri: fileUri },
        { shouldPlay: false }
      );
      soundRef.current = sound;
      sound.setOnPlaybackStatusUpdate((status) => {
        if (status.isLoaded && status.didJustFinish) {
          setIsSpeaking(false);
          sound.unloadAsync();
          FileSystem.deleteAsync(fileUri, { idempotent: true }).catch(() => {});
          soundRef.current = null;
        }
      });
      await forceSpeaker();
      await sound.playAsync();
    } catch {
      setIsSpeaking(false);
    }
  }, []);

  const speakServer = useCallback(async (text: string) => {
    if (!text || !serverIp) return;
    try {
      setIsSpeaking(true);
      const res = await fetch(`http://${serverIp}:${port}/speak`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text }),
      });
      const data = await res.json();
      if (data.audio_base64) {
        await playBase64Audio(data.audio_base64);
        return;
      }
      setIsSpeaking(false);
    } catch {
      setIsSpeaking(false);
    }
  }, [serverIp, port, playBase64Audio]);

  const loadSettings = useCallback(async () => {
    try {
      const ip = (await AsyncStorage.getItem(ASL_IP_KEY)) || '';
      const p = (await AsyncStorage.getItem(ASL_PORT_KEY)) || '8001';
      const ci = (await AsyncStorage.getItem(ASL_CAM_IP_KEY)) || '';
      const cp = (await AsyncStorage.getItem(ASL_CAM_PORT_KEY)) || '5000';
      const model = (await AsyncStorage.getItem(ASL_MODEL_KEY)) || 'gemini-2.5-flash';
      setServerIp(ip);
      setPort(p);
      setCamIp(ci);
      setCamPort(cp);
      setGeminiModel(model);
      geminiModelRef.current = model;
    } catch {} finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSettings();
    return () => {
      if (retryTimeoutRef.current) clearTimeout(retryTimeoutRef.current);
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
      if (soundRef.current) {
        soundRef.current.unloadAsync();
        soundRef.current = null;
      }
    };
  }, [loadSettings]);

  const saveIp = useCallback(async (ip: string) => {
    setServerIp(ip);
    await AsyncStorage.setItem(ASL_IP_KEY, ip);
  }, []);

  const savePort = useCallback(async (p: string) => {
    setPort(p);
    await AsyncStorage.setItem(ASL_PORT_KEY, p);
  }, []);

  const saveCamIp = useCallback(async (ip: string) => {
    setCamIp(ip);
    await AsyncStorage.setItem(ASL_CAM_IP_KEY, ip);
  }, []);

  const saveCamPort = useCallback(async (cp: string) => {
    setCamPort(cp);
    await AsyncStorage.setItem(ASL_CAM_PORT_KEY, cp);
  }, []);

  const changeModel = useCallback(async (model: string) => {
    setGeminiModel(model);
    geminiModelRef.current = model;
    await AsyncStorage.setItem(ASL_MODEL_KEY, model);
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ cmd: 'set_model', model }));
    }
  }, []);

  const connectWs = useCallback(() => {
    if (retryTimeoutRef.current) {
      clearTimeout(retryTimeoutRef.current);
      retryTimeoutRef.current = null;
    }
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    if (!serverIp) return;

    const url = `ws://${serverIp}:${port}/ws/events`;
    const ws = new WebSocket(url);

    ws.onopen = () => {
      setConnected(true);
      retryDelayRef.current = 1000;
      ws.send(JSON.stringify({ cmd: 'set_model', model: geminiModelRef.current }));
    };

    ws.onmessage = (event) => {
      try {
        const msg: any = JSON.parse(event.data);
        switch (msg.type) {
          case 'config':
            if (msg.rotate !== undefined && msg.rotate !== null) {
              setStreamRotation(msg.rotate);
            }
            break;
          case 'prediction':
            setCurrentLetter(msg.letter);
            setCurrentLetterEn(msg.letter_en);
            setCurrentConfidence(msg.confidence);
            if (msg.buffer_updated && msg.buffer) {
              setBuffer(msg.buffer);
            }
            setWordSuggestion(null);
            setNoHand(null);
            break;
          case 'word_suggestion':
            setWordSuggestion(msg);
            if ('audio_base64' in msg && msg.audio_base64) {
              playBase64Audio(msg.audio_base64);
            }
            break;
          case 'sentence_updated':
            setSentence(msg.sentence);
            break;
          case 'no_hand':
            setNoHand(msg);
            break;
          case 'buffer_cleared':
            setBuffer([]);
            setCurrentLetter('');
            setCurrentLetterEn('');
            setCurrentConfidence(0);
            setWordSuggestion(null);
            setSentence([]);
            break;
        }
      } catch {}
    };

    ws.onerror = () => setConnected(false);
    ws.onclose = () => {
      setConnected(false);
      const delay = retryDelayRef.current;
      retryDelayRef.current = Math.min(delay * 2, 30000);
      retryTimeoutRef.current = setTimeout(connectWs, delay);
    };

    wsRef.current = ws;
  }, [serverIp, port, playBase64Audio]);

  useEffect(() => {
    if (serverIp && !loading) {
      connectWs();
    }
  }, [serverIp, loading, connectWs]);

  const startStream = useCallback(() => {
    if (!camIp) return;
    mjpegUrlRef.current = `http://${camIp}:${camPort}/video_feed`;
    setStreaming(true);
  }, [camIp, camPort]);

  const stopStream = useCallback(() => {
    mjpegUrlRef.current = '';
    setStreaming(false);
  }, []);

  const mjpegHtml = useCallback(() => {
    if (!mjpegUrlRef.current) return '<html><body style="background:#000"></body></html>';
    const isRotated = streamRotation === 90 || streamRotation === -90;
    const scale = isRotated ? 'scale(0.75)' : 'scale(1)';
    return `
      <html>
      <body style="margin:0;background:#000;display:flex;align-items:center;justify-content:center;height:100%;overflow:hidden;">
        <img src="${mjpegUrlRef.current}"
             style="width:100%;height:100%;object-fit:contain;transform:rotate(${streamRotation}deg) ${scale};"
             onerror="this.style.display='none'"/>
      </body>
      </html>
    `;
  }, [streamRotation]);

  if (loading) {
    return (
      <View style={[styles.container, styles.centered]}>
        <ActivityIndicator size="large" color={colors.accent} />
      </View>
    );
  }

  return (
    <KeyboardAvoidingView style={styles.container} behavior={Platform.OS === 'ios' ? 'padding' : 'height'}>
      <View style={styles.header}>
        <Pressable onPress={() => router.back()} style={styles.backButton}>
          <Ionicons name="arrow-back" size={24} color={colors.text} />
        </Pressable>
        <Text style={styles.headerTitle}>Sign Language</Text>
        <View style={[styles.statusDot, { backgroundColor: connected ? colors.success : colors.error }]} />
      </View>

      <ScrollView
        showsVerticalScrollIndicator={false}
        contentContainerStyle={styles.scrollContent}
        keyboardShouldPersistTaps="handled"
      >
        <View style={styles.configCard}>
          <Text style={styles.configTitle}>Servers</Text>

          <Text style={styles.sectionSubtitle}>ASL Prediction</Text>
          <Text style={styles.inputLabel}>Server IP</Text>
          <TextInput
            style={styles.input}
            value={serverIp}
            onChangeText={saveIp}
            placeholder="192.168.xxx.xxx"
            placeholderTextColor={colors.textTertiary}
            autoCapitalize="none"
            autoCorrect={false}
            keyboardType="numbers-and-punctuation"
          />
          <Text style={styles.inputLabel}>Port</Text>
          <TextInput
            style={styles.input}
            value={port}
            onChangeText={savePort}
            placeholder="8001"
            placeholderTextColor={colors.textTertiary}
            keyboardType="number-pad"
          />

          <View style={styles.divider} />

          <Text style={styles.sectionSubtitle}>Camera Stream (Pi)</Text>
          <Text style={styles.inputLabel}>Camera IP</Text>
          <TextInput
            style={styles.input}
            value={camIp}
            onChangeText={saveCamIp}
            placeholder="192.168.xxx.xxx"
            placeholderTextColor={colors.textTertiary}
            autoCapitalize="none"
            autoCorrect={false}
            keyboardType="numbers-and-punctuation"
          />
            <Text style={styles.inputLabel}>Port</Text>
            <TextInput
              style={styles.input}
              value={camPort}
              onChangeText={saveCamPort}
              placeholder="5000"
              placeholderTextColor={colors.textTertiary}
              keyboardType="number-pad"
            />

            <View style={styles.divider} />

            <Text style={styles.sectionSubtitle}>Word Suggestion (Gemini)</Text>
            <View style={styles.modelRow}>
              {GEMINI_MODELS.map((m) => (
                <Pressable
                  key={m.id}
                  onPress={() => changeModel(m.id)}
                  style={[
                    styles.modelOption,
                    geminiModel === m.id && styles.modelOptionActive,
                  ]}
                >
                  <Text style={[
                    styles.modelOptionText,
                    geminiModel === m.id && styles.modelOptionTextActive,
                  ]}>
                    {m.label}
                  </Text>
                </Pressable>
              ))}
            </View>

            <View style={styles.configButtons}>
            <Pressable
              onPress={streaming ? stopStream : startStream}
              style={[styles.configBtn, streaming ? styles.stopBtn : styles.startBtn]}
            >
              <Text style={styles.configBtnText}>
                {streaming ? 'Stop Stream' : 'Start Stream'}
              </Text>
            </Pressable>
          </View>

          <View style={styles.statusRow}>
            <View style={[styles.miniDot, { backgroundColor: connected ? colors.success : colors.error }]} />
            <Text style={styles.statusText}>
              WS: {connected ? 'Connected' : 'Disconnected'}
            </Text>
            <View style={{ width: 16 }} />
            <View style={[styles.miniDot, { backgroundColor: streaming ? colors.success : colors.inactive }]} />
            <Text style={styles.statusText}>
              Cam: {streaming ? 'Streaming' : 'Off'}
            </Text>
          </View>
        </View>

        {streaming && (
          <View style={styles.videoContainer}>
            <WebView
              key={`video-stream-${streamRotation}`}
              source={{ html: mjpegHtml() }}
              style={styles.webview}
              originWhitelist={['*']}
              javaScriptEnabled={false}
              scrollEnabled={false}
              bounces={false}
              overScrollMode="never"
            />

            {/* Prediction overlay at bottom-center of video */}
            {currentLetter ? (
              <View style={styles.predictionBar}>
                <View style={styles.predictionBarLeft}>
                  <Text style={styles.predictionArabic}>{currentLetter}</Text>
                </View>
                <View style={styles.predictionBarRight}>
                  <Text style={styles.predictionName}>{currentLetterEn}</Text>
                  <Text style={styles.predictionConf}>
                    {(currentConfidence * 100).toFixed(0)}%
                  </Text>
                </View>
              </View>
            ) : null}

            {/* No hand indicator */}
            {noHand && (
              <View style={styles.noHandOverlay}>
                <Text style={styles.noHandText}>No hand</Text>
              </View>
            )}
          </View>
        )}

        {/* Buffer + Word suggestion + Sentence */}
        {buffer.length > 0 || wordSuggestion || sentence.length > 0 ? (
          <View style={styles.bufferCard}>
            <View style={styles.bufferHeader}>
              <Text style={styles.bufferLabel}>
                {wordSuggestion ? 'Word' : buffer.length > 0 ? 'Signing...' : 'Sentence'}
              </Text>
              <View style={styles.bufferActions}>
                {(sentence.length > 0 || wordSuggestion) ? (
                  <Pressable
                    onPress={() => {
                      const text = sentence.length > 0
                        ? sentence.join(' ')
                        : (wordSuggestion?.arabic || '');
                      speakServer(text);
                    }}
                    style={[styles.speakBtn, isSpeaking && styles.speakBtnActive]}
                    disabled={isSpeaking}
                  >
                    <Ionicons
                      name={isSpeaking ? 'volume-medium' : 'volume-high'}
                      size={18}
                      color={isSpeaking ? colors.textSecondary : colors.accent}
                    />
                    <Text style={[styles.speakBtnText, isSpeaking && { color: colors.textSecondary }]}>
                      {isSpeaking ? 'Playing...' : sentence.length > 0 ? 'Speak All' : 'Speak'}
                    </Text>
                  </Pressable>
                ) : null}
                {sentence.length > 0 || buffer.length > 0 ? (
                  <Pressable
                    onPress={() => {
                      if (wsRef.current?.readyState === WebSocket.OPEN) {
                        wsRef.current.send(JSON.stringify({ cmd: 'clear' }));
                      }
                    }}
                    style={styles.clearBtn}
                  >
                    <Ionicons name="close-circle" size={18} color={colors.textSecondary} />
                    <Text style={styles.clearBtnText}>Clear</Text>
                  </Pressable>
                ) : null}
              </View>
            </View>
            {wordSuggestion ? (
              <View style={styles.wordSuggestionRow}>
                <Text style={styles.wordSuggestionText}>{wordSuggestion.arabic}</Text>
                {wordSuggestion.english ? (
                  <Text style={styles.wordSuggestionEn}>{wordSuggestion.english}</Text>
                ) : geminiModel === 'disabled' ? (
                  <Text style={styles.wordSuggestionEn}>raw</Text>
                ) : null}
              </View>
            ) : buffer.length > 0 ? (
              <View style={styles.bufferRow}>
                {buffer.map((letter, i) => (
                  <View key={i} style={styles.bufferChip}>
                    <Text style={styles.bufferChipText}>{letter}</Text>
                  </View>
                ))}
              </View>
            ) : null}
            {sentence.length > 0 && (
              <ScrollView style={styles.sentenceScroll} horizontal showsHorizontalScrollIndicator={false}>
                {sentence.map((word, i) => (
                  <View key={i} style={styles.sentenceChip}>
                    <Text style={styles.sentenceChipText}>{word}</Text>
                  </View>
                ))}
              </ScrollView>
            )}
          </View>
        ) : streaming ? (
          <View style={styles.bufferCard}>
            <Text style={styles.bufferEmpty}>Waiting for signs...</Text>
          </View>
        ) : null}

        {noHand && noHand.buffer_size > 0 && (
          <Text style={styles.noHandInfo}>
            Buffer will process in {(noHand.remaining).toFixed(1)}s
          </Text>
        )}

        {!streaming && !connected && (
          <Text style={styles.hint}>
            Enter the Server IP for ASL predictions and Pi IP for the camera stream, then tap Start Stream.
          </Text>
        )}
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

function getStyles(colors: any) {
  return StyleSheet.create({
    container: {
      flex: 1,
      backgroundColor: colors.background,
    },
    centered: {
      justifyContent: 'center',
      alignItems: 'center',
    },
    scrollContent: {
      padding: 16,
      paddingBottom: 40,
    },
    header: {
      flexDirection: 'row',
      alignItems: 'center',
      paddingTop: 56,
      paddingBottom: 12,
      paddingHorizontal: 16,
      backgroundColor: colors.card,
      borderBottomWidth: 1,
      borderBottomColor: colors.border,
    },
    backButton: {
      marginRight: 12,
      padding: 4,
    },
    headerTitle: {
      flex: 1,
      fontSize: 20,
      fontWeight: '700',
      color: colors.text,
    },
    statusDot: {
      width: 12,
      height: 12,
      borderRadius: 6,
    },
    configCard: {
      backgroundColor: colors.card,
      borderRadius: 16,
      padding: 16,
      borderWidth: 1,
      borderColor: colors.border,
      marginBottom: 16,
    },
    configTitle: {
      fontSize: 16,
      fontWeight: '700',
      color: colors.text,
      marginBottom: 12,
    },
    sectionSubtitle: {
      fontSize: 13,
      fontWeight: '700',
      color: colors.textSecondary,
      marginBottom: 8,
      textTransform: 'uppercase',
      letterSpacing: 0.5,
    },
    divider: {
      height: 1,
      backgroundColor: colors.divider,
      marginVertical: 12,
    },
    inputLabel: {
      fontSize: 12,
      fontWeight: '700',
      color: colors.textSecondary,
      marginBottom: 6,
      textTransform: 'uppercase',
      letterSpacing: 0.5,
    },
    input: {
      backgroundColor: colors.shade,
      borderRadius: 12,
      paddingHorizontal: 14,
      height: 46,
      fontSize: 15,
      color: colors.text,
      fontWeight: '600',
      borderWidth: 1.5,
      borderColor: colors.borderLight,
      marginBottom: 12,
    },
    portRow: {
      flexDirection: 'row',
      gap: 12,
    },
    portField: {
      flex: 1,
    },
    modelRow: {
      flexDirection: 'row',
      flexWrap: 'wrap',
      gap: 6,
      marginBottom: 12,
    },
    modelOption: {
      paddingHorizontal: 14,
      paddingVertical: 8,
      borderRadius: 8,
      backgroundColor: colors.shade,
      borderWidth: 1.5,
      borderColor: colors.borderLight,
    },
    modelOptionActive: {
      backgroundColor: colors.accent,
      borderColor: colors.accent,
    },
    modelOptionText: {
      fontSize: 13,
      fontWeight: '700',
      color: colors.textSecondary,
    },
    modelOptionTextActive: {
      color: '#fff',
    },
    configButtons: {
      flexDirection: 'row',
      gap: 12,
      marginTop: 4,
    },
    configBtn: {
      flex: 1,
      height: 46,
      borderRadius: 12,
      justifyContent: 'center',
      alignItems: 'center',
    },
    startBtn: {
      backgroundColor: colors.accent,
    },
    stopBtn: {
      backgroundColor: colors.error,
    },
    configBtnText: {
      fontSize: 15,
      fontWeight: '800',
      color: '#fff',
    },
    statusRow: {
      flexDirection: 'row',
      alignItems: 'center',
      marginTop: 12,
    },
    miniDot: {
      width: 8,
      height: 8,
      borderRadius: 4,
      marginRight: 6,
    },
    statusText: {
      fontSize: 13,
      color: colors.textSecondary,
      fontWeight: '600',
    },
    videoContainer: {
      width: '100%',
      aspectRatio: 4 / 3,
      backgroundColor: '#000',
      borderRadius: 12,
      overflow: 'hidden',
      position: 'relative',
      marginBottom: 16,
    },
    webview: {
      width: '100%',
      height: '100%',
      backgroundColor: '#000',
    },
    predictionBar: {
      position: 'absolute',
      bottom: 0,
      left: 0,
      right: 0,
      flexDirection: 'row',
      alignItems: 'center',
      backgroundColor: 'rgba(0,0,0,0.7)',
      paddingHorizontal: 16,
      paddingVertical: 10,
    },
    predictionBarLeft: {
      marginRight: 12,
    },
    predictionBarRight: {
      flex: 1,
    },
    predictionArabic: {
      fontSize: 40,
      fontWeight: '800',
      color: '#fff',
    },
    predictionName: {
      fontSize: 15,
      color: '#ccc',
      fontWeight: '600',
    },
    predictionConf: {
      fontSize: 13,
      color: '#4caf50',
      fontFamily: 'monospace',
      fontWeight: '700',
    },
    noHandOverlay: {
      position: 'absolute',
      top: 0,
      left: 0,
      right: 0,
      alignItems: 'center',
      paddingTop: 12,
    },
    noHandText: {
      backgroundColor: 'rgba(255,80,80,0.8)',
      color: '#fff',
      fontSize: 14,
      fontWeight: '800',
      paddingHorizontal: 14,
      paddingVertical: 4,
      borderRadius: 6,
      overflow: 'hidden',
    },
    bufferCard: {
      backgroundColor: colors.card,
      borderRadius: 12,
      padding: 14,
      borderWidth: 1,
      borderColor: colors.border,
      marginBottom: 12,
    },
    bufferHeader: {
      flexDirection: 'row',
      alignItems: 'center',
      justifyContent: 'space-between',
      marginBottom: 8,
    },
    bufferLabel: {
      fontSize: 13,
      fontWeight: '700',
      color: colors.textSecondary,
      textTransform: 'uppercase',
      letterSpacing: 0.5,
    },
    bufferActions: {
      flexDirection: 'row',
      alignItems: 'center',
      gap: 6,
    },
    speakBtn: {
      flexDirection: 'row',
      alignItems: 'center',
      gap: 4,
      paddingHorizontal: 10,
      paddingVertical: 4,
      borderRadius: 6,
      backgroundColor: colors.shade,
    },
    speakBtnActive: {
      opacity: 0.7,
    },
    speakBtnText: {
      fontSize: 12,
      fontWeight: '700',
      color: colors.accent,
    },
    clearBtn: {
      flexDirection: 'row',
      alignItems: 'center',
      gap: 4,
      paddingHorizontal: 8,
      paddingVertical: 4,
      borderRadius: 6,
      backgroundColor: colors.shade,
    },
    clearBtnText: {
      fontSize: 12,
      fontWeight: '700',
      color: colors.textSecondary,
    },
    bufferRow: {
      flexDirection: 'row',
      flexWrap: 'wrap',
      gap: 6,
    },
    bufferChip: {
      backgroundColor: colors.chipBg || colors.shade,
      borderWidth: 1,
      borderColor: colors.chipBorder || colors.borderLight,
      borderRadius: 8,
      paddingHorizontal: 12,
      paddingVertical: 6,
    },
    bufferChipText: {
      fontSize: 20,
      fontWeight: '700',
      color: colors.text,
    },
    sentenceScroll: {
      marginTop: 10,
      paddingTop: 10,
      borderTopWidth: 1,
      borderTopColor: colors.divider || colors.borderLight,
    },
    sentenceChip: {
      backgroundColor: colors.cardAlt || colors.surface,
      borderRadius: 12,
      paddingHorizontal: 14,
      paddingVertical: 8,
      marginRight: 8,
    },
    sentenceChipText: {
      fontSize: 18,
      fontWeight: '600',
      color: colors.accent,
    },
    bufferEmpty: {
      fontSize: 14,
      color: colors.textSecondary,
      fontStyle: 'italic',
    },
    wordSuggestionRow: {
      marginTop: 10,
      paddingTop: 10,
      borderTopWidth: 1,
      borderTopColor: colors.divider || colors.borderLight,
      flexDirection: 'row',
      alignItems: 'center',
      gap: 8,
    },
    wordSuggestionText: {
      fontSize: 22,
      fontWeight: '700',
      color: colors.accent,
    },
    wordSuggestionEn: {
      fontSize: 14,
      color: colors.textSecondary,
    },
    noHandInfo: {
      fontSize: 13,
      color: colors.warning,
      textAlign: 'center',
      marginTop: -4,
      marginBottom: 12,
    },
    hint: {
      fontSize: 14,
      color: colors.textSecondary,
      textAlign: 'center',
      marginTop: 40,
      fontStyle: 'italic',
    },
  });
}
