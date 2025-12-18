declare module 'whisper.rn' {
  export const initWhisper: (options: { filePath: string }) => Promise<any>;

  export class RealtimeTranscriber {
    constructor(options: { 
      filePath: string; 
      language?: string; 
      model?: string;
      maxLen?: number;
      beamSize?: number;
      realtimeAudioSec?: number;
      // VAD IS THE FIX FOR REPETITION
      vad?: {
        enable: boolean;
        lowThreshold?: number;
        highThreshold?: number;
        minSpeechDurationMs?: number;
      };
    });
    on(event: 'transcribe', callback: (data: { result: string; isCapturing: boolean }) => void): void;
    start(): Promise<void>;
    stop(): Promise<void>;
    release(): Promise<void>;
  }
}