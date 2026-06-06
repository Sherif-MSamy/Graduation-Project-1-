import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
} from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';

// ── Types ────────────────────────────────────────────────────────────────

export type MicSource = 'internal' | 'pi_ws';
export type PiWsStatus = 'disconnected' | 'connecting' | 'connected' | 'failed';
export type AudioDataCallback = (pcm: Int16Array) => void;

interface AudioSourceContextType {
  micSource: MicSource;
  piWsStatus: PiWsStatus;
  piWsUrl: string;
  setMicSource: (source: MicSource) => Promise<void>;
  setPiWsUrl: (url: string) => Promise<void>;
  connectPiWs: () => Promise<void>;
  disconnectPiWs: () => Promise<void>;
  /** Subscribe to PCM16 mono 16 kHz chunks. Returns an unsubscribe fn. */
  onAudioData: (cb: AudioDataCallback) => () => void;
}

// ── Constants ────────────────────────────────────────────────────────────

const STORAGE_KEY_MIC_SOURCE = 'micSource';
const STORAGE_KEY_PI_WS_URL = 'piWsUrl';
const DEFAULT_WS_URL = 'ws://192.168.1.65:8765';

// ── Context ──────────────────────────────────────────────────────────────

const AudioSourceContext = createContext<AudioSourceContextType | undefined>(undefined);

// ── Provider ─────────────────────────────────────────────────────────────

export const AudioSourceProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [micSource, setMicSourceState] = useState<MicSource>('internal');
  const [piWsStatus, setPiWsStatus] = useState<PiWsStatus>('disconnected');
  const [piWsUrl, setPiWsUrlState] = useState(DEFAULT_WS_URL);

  const wsRef = useRef<WebSocket | null>(null);
  const subscribersRef = useRef<Set<AudioDataCallback>>(new Set());
  const autoReconnectRef = useRef(false);
  const prevStatusRef = useRef<PiWsStatus>('disconnected');

  // --- DIAGNOSTIC: aggregate ~1s of inbound-stream stats ---
  const audioDiagRef = useRef({ rawBytes: 0, samples: 0, sumSq: 0, peak: 0, events: 0 });
  const audioDiagTimerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  // ── Load saved preferences on mount ──────────────────────────────────

  useEffect(() => {
    (async () => {
      try {
        const savedSource = await AsyncStorage.getItem(STORAGE_KEY_MIC_SOURCE);
        if (savedSource === 'internal' || savedSource === 'pi_ws') {
          setMicSourceState(savedSource);
        }
        const savedUrl = await AsyncStorage.getItem(STORAGE_KEY_PI_WS_URL);
        if (savedUrl) {
          setPiWsUrlState(savedUrl);
        }
      } catch { /* ignore */ }
    })();
  }, []);

  // ── WebSocket connection management ─────────────────────────────────

  const stopDiag = useCallback(() => {
    if (audioDiagTimerRef.current) {
      clearInterval(audioDiagTimerRef.current);
      audioDiagTimerRef.current = null;
    }
  }, []);

  const startDiag = useCallback(() => {
    stopDiag();
    audioDiagRef.current = { rawBytes: 0, samples: 0, sumSq: 0, peak: 0, events: 0 };
    audioDiagTimerRef.current = setInterval(() => {
      const d = audioDiagRef.current;
      const rms = d.samples ? Math.sqrt(d.sumSq / d.samples) : 0;
      console.log(
        `[WS-AUDIO] events=${d.events} raw=${d.rawBytes}B/s samples=${d.samples}/s ` +
        `peak=${d.peak} rms=${rms.toFixed(0)} (norm=${(rms / 32768).toFixed(4)}) ` +
        `subs=${subscribersRef.current.size}`
      );
      d.rawBytes = 0;
      d.samples = 0;
      d.sumSq = 0;
      d.peak = 0;
      d.events = 0;
    }, 1000);
  }, [stopDiag]);

  const disconnectPiWs = useCallback(async () => {
    autoReconnectRef.current = false;
    stopDiag();
    if (wsRef.current) {
      wsRef.current.onopen = null;
      wsRef.current.onmessage = null;
      wsRef.current.onerror = null;
      wsRef.current.onclose = null;
      try {
        wsRef.current.close();
      } catch { /* ignore */ }
      wsRef.current = null;
    }
    setPiWsStatus('disconnected');
  }, [stopDiag]);

  const connectPiWs = useCallback(async () => {
    await disconnectPiWs();

    if (!piWsUrl) {
      setPiWsStatus('failed');
      return;
    }

    autoReconnectRef.current = false;
    setPiWsStatus('connecting');

    try {
      const ws = new WebSocket(piWsUrl);
      ws.binaryType = 'arraybuffer';
      wsRef.current = ws;

      ws.onopen = () => {
        console.log('[WS-AUDIO] Connected to PI-MICs WebSocket');
        autoReconnectRef.current = true;
        setPiWsStatus('connected');
        startDiag();
      };

      ws.onmessage = (e: any) => {
        if (!(e.data instanceof ArrayBuffer)) return;
        const data: ArrayBuffer = e.data;
        if (data.byteLength < 2) return;

        audioDiagRef.current.events += 1;
        audioDiagRef.current.rawBytes += data.byteLength;

        const pcm16 = new Int16Array(data);
        audioDiagRef.current.samples += pcm16.length;
        let peak = 0;
        for (let i = 0; i < pcm16.length; i++) {
          const v = pcm16[i];
          audioDiagRef.current.sumSq += v * v;
          const a = v < 0 ? -v : v;
          if (a > peak) peak = a;
          if (a > audioDiagRef.current.peak) audioDiagRef.current.peak = a;
        }

        // Amplify quiet audio (2.5x gain, clamped to Int16 range)
        const gain = 2.5;
        if (peak > 0 && peak < 12000) {
          for (let i = 0; i < pcm16.length; i++) {
            const v = Math.round(pcm16[i] * gain);
            pcm16[i] = v > 32767 ? 32767 : v < -32768 ? -32768 : v;
          }
        }

        subscribersRef.current.forEach((cb) => {
          try {
            cb(pcm16);
          } catch (cbErr) {
            console.error('[WS-AUDIO] subscriber error:', cbErr);
          }
        });
      };

      ws.onerror = () => {
        console.log('[WS-AUDIO] WebSocket error');
        setPiWsStatus('failed');
      };

      ws.onclose = () => {
        console.log('[WS-AUDIO] WebSocket closed');
        stopDiag();
        wsRef.current = null;
        setPiWsStatus('disconnected');
        autoReconnectRef.current = false;
      };
    } catch (e) {
      console.error('[WS-AUDIO] connection error:', e);
      setPiWsStatus('failed');
    }
  }, [piWsUrl, disconnectPiWs, startDiag, stopDiag]);

  // ── Auto-connect PI-WS when source changes to 'pi_ws' ──────────────
  useEffect(() => {
    if (micSource === 'pi_ws') {
      connectPiWs();
    } else {
      disconnectPiWs();
    }
    return () => {
      disconnectPiWs();
    };
  }, [micSource]); // eslint-disable-line react-hooks/exhaustive-deps

  // ── Fallback to internal mic when PI-WS fails or disconnects ────
  useEffect(() => {
    if (micSource !== 'pi_ws') return;
    const prev = prevStatusRef.current;
    prevStatusRef.current = piWsStatus;
    if (piWsStatus === 'failed' ||
        (piWsStatus === 'disconnected' && (prev === 'connected' || prev === 'connecting'))) {
      setMicSource('internal');
    }
  }, [piWsStatus, micSource, setMicSource]);

  // ── Cleanup on unmount ──────────────────────────────────────────────
  useEffect(() => {
    return () => {
      autoReconnectRef.current = false;
      disconnectPiWs();
    };
  }, [disconnectPiWs]);

  // ── Public API ─────────────────────────────────────────────────────

  const setMicSource = useCallback(async (source: MicSource) => {
    setMicSourceState(source);
    await AsyncStorage.setItem(STORAGE_KEY_MIC_SOURCE, source).catch(() => {});
  }, []);

  const setPiWsUrl = useCallback(async (url: string) => {
    setPiWsUrlState(url);
    await AsyncStorage.setItem(STORAGE_KEY_PI_WS_URL, url).catch(() => {});
  }, []);

  const onAudioData = useCallback((cb: AudioDataCallback) => {
    subscribersRef.current.add(cb);
    return () => {
      subscribersRef.current.delete(cb);
    };
  }, []);

  return (
    <AudioSourceContext.Provider
      value={{
        micSource,
        piWsStatus,
        piWsUrl,
        setMicSource,
        setPiWsUrl,
        connectPiWs,
        disconnectPiWs,
        onAudioData,
      }}
    >
      {children}
    </AudioSourceContext.Provider>
  );
};

// ── Hook ─────────────────────────────────────────────────────────────────

export const useAudioSource = () => {
  const context = useContext(AudioSourceContext);
  if (context === undefined) {
    throw new Error('useAudioSource must be used within an AudioSourceProvider');
  }
  return context;
};
