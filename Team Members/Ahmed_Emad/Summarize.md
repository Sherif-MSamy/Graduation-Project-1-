# Summarization For Ahmed's Work
## Esp32 Not working
### 🚦 Bottlenecks & Limitations
1. **Processing Power**
   - ESP32 runs at ~600 MIPS max.  
   - Cannot handle heavy real-time video compression.  
   - Mostly sends **JPEG frames (MJPEG streaming)**.

2. **Memory**
   - Limited SRAM (~520 KB).  
   - Restricts frame buffering and higher resolution video.

---
### 📌 Summary
- ESP32 is suitable for **low-resolution, low-FPS video streaming** , It can't handle video prossecing. 
- Works well for **object detection, face recognition, and simple AI tasks**.  
- Not suitable for high-quality, real-time video.  
- Mostly not suitable for our project ([Read More](./Esp32.md))

## Alternatives That we can work with

### 1. 🥝 Raspberry Pi Zero 2 W
- **Size:** ~65 × 30 mm (tiny, almost like ESP32)  
- **CPU/RAM:** Quad-core Cortex-A53, 512 MB RAM  
- **Camera:** CSI interface (e.g., Pi Camera v2 – 8MP, 1080p30)  
- **Audio:** USB sound cards or I²S microphones  
- **Software Support:** PyTorch, TensorFlow Lite, OpenCV  
- **Use Case:** Can capture **video (lip reading)** and **audio (transcription)** simultaneously  

**Price: 2000-4000 Pounds**

✅ Tiny, cheap   
❌ Limited RAM → not good for very heavy AI models  

---

### 2. 🥝 Raspberry Pi 4 / Pi 5
- **RAM:** Up to 8 GB  
- **Performance:** Pi 5 is ~2–3× faster than Pi 4  
- **Connectivity:** Dual-band Wi-Fi (2.4/5 GHz, faster)  
- **Camera & Audio:** Multiple camera/mic options  
- **Streaming:** Can handle real-time **1080p/30fps** or even **4K** streaming  
- **AI:** Can run Whisper, OpenCV, and lip-reading models directly  

**Price: 5000-10000 Pounds**

✅ Still fairly compact, very capable  
❌ Larger than Pi Zero / ESP32-class boards  

---

### 3. 🚀 NVIDIA Jetson Nano / Jetson Orin Nano
- **Design:** Built for AI vision and speech applications  
- **Video & Audio:** Handles **HD video input + audio** simultaneously  
- **Acceleration:** GPU (CUDA cores) → runs heavy models like Whisper, CNNs for lip reading  
- **Size:** ~70 × 45 mm (still pocket-sized)  
- **Power:** ~5–10 W  

**Price: 13000 Pounds**

✅ Real-time AI possible **on-device**  
❌ More power hungry, pricier  

# Context In AI Models

## What is “Context” in Models?

**Context** refers to additional information surrounding the input that can help interpret it correctly. This can be:

* Earlier parts of the conversation or document
* Domain knowledge (vocabulary, entities)
* Metadata (speaker, style, topic)
* Accompanying modalities (audio, phonemes, etc.)

🔹 **Context window** = the span of input the model can attend to at once (number of tokens or time duration).
If something is outside the window, the model “forgets” it unless special mechanisms are used.

🔹 **In-context learning** = the model learns from examples given in the prompt (without retraining) to figure out what to do.

---

## Why Context Helps

* **Disambiguation**
  Words that sound similar or are ambiguous are resolved better if you know what came before or what the topic is.

* **Consistency**
  Maintains references, style, and speaker identity across long text.

* **Correction of ASR errors**
  Many errors are local (e.g., hearing *“meet”* instead of *“meat”*) but correcting them requires knowing whether the context makes sense.

* **Rare words / Named Entities**
  If a rare term appears once, remembering it helps—the model should stick to it in later parts.

---

## How Models Incorporate Context

| Technique                                    | How It’s Implemented                             |
| -------------------------------------------- | ---------------------------------------------------------------- |
| **Retrieval-based context**                  | Keep a datastore of previously seen text or documents; retrieve relevant context (similar sentences or topics) to feed into the model. *Example: kNN retrieval.* |
| **Sliding windows / chunking**               | For long transcripts, process in overlapping “chunks” so some context is shared. Helps preserve coherence. Used in *Chain of Correction*.                        |
| **Multi-hypothesis lists (N-best, lattice)** | Instead of giving only the top ASR output, provide multiple possible outputs; the correction model / LLM chooses which variant fits best.                        |
| **Multimodal signals**                       | Use phoneme information or acoustic features along with text, to reduce phonetic ambiguity. *Example: PMF-CEC with phoneme-augmented fusion.*                    |
| **Error detection + selective correction**   | First detect likely mistakes, then only apply correction where confidence is low, to avoid overcorrection.                                                       |
| **Language model / LLM integration**         | Use pretrained LMs or LLMs either as rescoring modules, or full text correction models; combining ASR output with contextual understanding.                      |

---

## Why Context Matters in ASR

**Without context:**

> Audio: *“I need to book a flight to Rome.”*   
> Raw ASR: *“I need to cook a light to roam.”*

**With context (language model + domain knowledge):**

> ✅ *“I need to book a flight to Rome.”*
