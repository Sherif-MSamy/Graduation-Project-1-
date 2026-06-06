import { serve } from "bun";
import { Transcriber } from "./transcriber";
import { AVAILABLE_MODELS, isModelDownloaded, downloadModel, listLocalModels, type WhisperModel } from "./models";

const transcriber = new Transcriber();

// Initialize with default model
await transcriber.init("large-v3-egyptian");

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

  websocket: {
    open(ws) {
      console.log("WebSocket opened");
      // Send initial state
      ws.send(JSON.stringify({ 
        type: "models", 
        available: AVAILABLE_MODELS, 
        downloaded: listLocalModels() 
      }));
    },
    async message(ws, message) {
      const data = ws.data;
      console.log(`[WS] Incoming message: type=${typeof message}, length=${message instanceof ArrayBuffer ? message.byteLength : (typeof message === 'string' ? message.length : 'unknown')}`);
      
      if (typeof message === "string") {
        console.log(`[WS] Text payload: ${message}`);
        const payload = JSON.parse(message);
        
        if (payload.type === "reset") {
          data.audioBuffer = new Int16Array(0);
          const response = JSON.stringify({ type: "reset" });
          ws.send(response);
          console.log(`[WS] Sent: ${response}`);
        } 
        else if (payload.type === "set_language") {
          data.language = payload.language || "en";
          console.log(`[WS] Language set to: ${data.language}`);
        }
        else if (payload.type === "download_model") {
          const model = payload.model as WhisperModel;
          try {
            console.log(`[WS] Starting download for: ${model}`);
            ws.send(JSON.stringify({ type: "download_start", model }));
            await downloadModel(model, (progress) => {
              ws.send(JSON.stringify({ type: "download_progress", model, progress }));
            });
            ws.send(JSON.stringify({ type: "download_complete", model, downloaded: listLocalModels() }));
          } catch (err) {
            console.error(`[WS] Download error: ${err}`);
            ws.send(JSON.stringify({ type: "error", message: `Download failed: ${err}` }));
          }
        }
        else if (payload.type === "switch_model") {
          const model = payload.model as WhisperModel;
          if (!isModelDownloaded(model)) {
            ws.send(JSON.stringify({ type: "error", message: "Model not downloaded" }));
            return;
          }
          try {
            console.log(`[WS] Switching to model: ${model}`);
            ws.send(JSON.stringify({ type: "switching_model", model }));
            await transcriber.init(model);
            ws.send(JSON.stringify({ type: "switched_model", model }));
          } catch (err) {
            console.error(`[WS] Switch error: ${err}`);
            ws.send(JSON.stringify({ type: "error", message: `Switch failed: ${err}` }));
          }
        }
        return;
      }

      // Audio processing
      try {
        const chunk = new Int16Array(message);
        const newBuffer = new Int16Array(data.audioBuffer.length + chunk.length);
        newBuffer.set(data.audioBuffer);
        newBuffer.set(chunk, data.audioBuffer.length);
        data.audioBuffer = newBuffer;
      } catch (err) {
        console.error("[WS] Error in audio processing:", err);
      }

      const MAX_SAMPLES = 16000 * 30; // 30s rolling window
      if (data.audioBuffer.length > MAX_SAMPLES) {
        data.audioBuffer = data.audioBuffer.slice(-MAX_SAMPLES);
      }

      if (!data.isTranscribing && data.audioBuffer.length >= 16000 * 1.5) {
        data.isTranscribing = true;
        try {
          console.log(`[WS] Transcribing ${data.audioBuffer.length} samples...`);
          const currentBuffer = data.audioBuffer.slice();
          const result = await transcriber.transcribe(currentBuffer.buffer, data.language, (text) => {
            const partial = JSON.stringify({ type: "partial", text });
            ws.send(partial);
            console.log(`[WS] Sent Partial: ${text}`);
          });
          const final = JSON.stringify({ type: "final", text: result.result });
          ws.send(final);
          console.log(`[WS] Sent Final: ${result.result}`);
        } catch (err) {
          console.error("[WS] Transcription error:", err);
        } finally {
          data.isTranscribing = false;
        }
      }
    },
    close(ws) {
      console.log("WebSocket closed");
    },
  },

  development: process.env.NODE_ENV !== "production" && {
    hmr: true,
    console: true,
  },
});

console.log(`🚀 Whisper Server running at ${server.url}`);
