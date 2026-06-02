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
};

type NoHand = {
  type: 'no_hand';
  elapsed: number;
  remaining: number;
  buffer_size: number;
};

type WsMessage = Prediction | WordSuggestion | NoHand | { type: string };

const ASL_IP_KEY = 'aslServerIp';
const ASL_PORT_KEY = 'aslServerPort';
const ASL_CAM_IP_KEY = 'aslCamIp';
const ASL_CAM_PORT_KEY = 'aslCamPort';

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
  const [noHand, setNoHand] = useState<NoHand | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const mjpegUrlRef = useRef('');

  const loadSettings = useCallback(async () => {
    try {
      const ip = (await AsyncStorage.getItem(ASL_IP_KEY)) || '';
      const p = (await AsyncStorage.getItem(ASL_PORT_KEY)) || '8001';
      const ci = (await AsyncStorage.getItem(ASL_CAM_IP_KEY)) || '';
      const cp = (await AsyncStorage.getItem(ASL_CAM_PORT_KEY)) || '5000';
      setServerIp(ip);
      setPort(p);
      setCamIp(ci);
      setCamPort(cp);
    } catch {} finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSettings();
    return () => {
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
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

  const connectWs = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    if (!serverIp) return;

    const url = `ws://${serverIp}:${port}/ws/events`;
    const ws = new WebSocket(url);

    ws.onopen = () => {
      setConnected(true);
    };

    ws.onmessage = (event) => {
      try {
        const msg: WsMessage = JSON.parse(event.data);
        switch (msg.type) {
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
            setBuffer([]);
            break;
          case 'no_hand':
            setNoHand(msg);
            break;
          case 'buffer_cleared':
            setBuffer([]);
            setCurrentLetter('');
            setCurrentConfidence(0);
            setWordSuggestion(null);
            break;
        }
      } catch {}
    };

    ws.onerror = () => setConnected(false);
    ws.onclose = () => {
      setConnected(false);
      setTimeout(connectWs, 3000);
    };

    wsRef.current = ws;
  }, [serverIp, port]);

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
    return `
      <html>
      <body style="margin:0;background:#000;display:flex;align-items:center;justify-content:center;height:100%">
        <img src="${mjpegUrlRef.current}"
             style="width:100%;height:100%;object-fit:contain"
             onerror="this.style.display='none'"/>
        <p style="color:#666;font-family:sans-serif;position:absolute">Loading stream...</p>
      </body>
      </html>
    `;
  }, []);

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
            placeholder="192.168.1.100"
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
            placeholder="192.168.1.65"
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

        {/* Buffer + Word suggestion row */}
        {buffer.length > 0 || wordSuggestion ? (
          <View style={styles.bufferCard}>
            <View style={styles.bufferHeader}>
              <Text style={styles.bufferLabel}>
                {wordSuggestion ? 'Recognized' : `${buffer.length} letter${buffer.length !== 1 ? 's' : ''}`}
              </Text>
              {buffer.length > 0 ? (
                <Pressable
                  onPress={() => {
                    fetch(`http://${serverIp}:${port}/clear`, { method: 'POST' }).catch(() => {});
                    setBuffer([]);
                    setCurrentLetter('');
                    setCurrentLetterEn('');
                    setCurrentConfidence(0);
                    setWordSuggestion(null);
                  }}
                  style={styles.clearBtn}
                >
                  <Ionicons name="close-circle" size={18} color={colors.textSecondary} />
                  <Text style={styles.clearBtnText}>Clear</Text>
                </Pressable>
              ) : null}
            </View>
            <View style={styles.bufferRow}>
              {buffer.map((letter, i) => (
                <View key={i} style={styles.bufferChip}>
                  <Text style={styles.bufferChipText}>{letter}</Text>
                </View>
              ))}
              {buffer.length === 0 && wordSuggestion ? (
                <View style={styles.bufferChip}>
                  <Text style={styles.bufferChipText}>{wordSuggestion.arabic}</Text>
                </View>
              ) : null}
            </View>
            {wordSuggestion ? (
              <View style={styles.wordSuggestionRow}>
                <Text style={styles.wordSuggestionText}>{wordSuggestion.arabic}</Text>
                {wordSuggestion.english ? (
                  <Text style={styles.wordSuggestionEn}>{wordSuggestion.english}</Text>
                ) : null}
              </View>
            ) : null}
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
            Enter the laptop IP for ASL predictions and Pi IP for the camera stream, then tap Start Stream.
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
