# Summarization For Ahmed's Work

## Esp32 Not working
- ESP32 is suitable for **low-resolution, low-FPS video streaming** , It can't handle video prossecing. 
- Works well for **object detection, face recognition, and simple AI tasks**.  
- Not suitable for high-quality, real-time video.  
- Mostly not suitable for our project.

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

There is Some Alternatives to Esp32 that we can consider to use [Here](Alternatives%20to%20ESP32.md)

## Context In AI Models
**Context** in AI models is crucial extra information—like earlier conversation, domain knowledge, or metadata—that helps correctly interpret input.

---

### Key Concepts

* **Context window:** The maximum span of input (tokens or duration) a model can attend to at once. Information outside this window is 'forgotten' unless special mechanisms are used.
* **In-context learning:** The model learns a task from examples provided directly within the prompt, without needing to be retrained.

---

### Why Context Is Important

Context is vital for improving model performance, especially in tasks like Automatic Speech Recognition (ASR):

* **Disambiguation:** Resolving ambiguous words or sounds (e.g., distinguishing "meet" from "meat").
* **Consistency:** Maintaining references, style, and identity across longer inputs.
* **Correction of Errors:** Fixing localized errors (like ASR mistakes) by checking if the surrounding text makes sense.
* **Handling Rare Terms:** Remembering rare words or named entities for consistent use throughout the text.

[Read more about Context](Context%20In%20AI%20Models.md)

## Papers
1. **[ASR Error Correction using Large Language Models](./summaries/ASR_Error_Correction_Summary.md)**
   *This paper explores how Large Language Models (LLMs) can significantly improve Automatic Speech Recognition (ASR) accuracy by correcting errors in transcriptions, especially by leveraging N-best lists and constrained decoding for more robust performance.*
   [Detailed Resource (PDF)](./Papers/ASR%20Error%20Correction%20using%20Large%20Language%20Modelsst.pdf)

2. **[Can Whisper perform speech-based in-context learning?](./summaries/Whisper_In_Context_Learning_Summary.md)**
   *This research investigates the in-context learning capabilities of OpenAI's Whisper ASR models, introducing Speech-based In-Context Learning (SICL) to adapt models at test-time with minimal examples, leading to notable Word Error Rate reductions in dialectal speech.*
   [Detailed Resource (PDF)](./Papers/Can%20Whisper%20perform%20speech-based%20in-context%20learning_.pdf)

3. **[End-to-End Speech Recognition Contextualization with Large Language Models](./summaries/End-to-End_Speech_Recognition_Contextualization_with_Large_Language_Models.md)**
   *This paper explores how Large Language Models (LLMs) can significantly improve Automatic Speech Recognition (ASR) accuracy by correcting errors in transcriptions, especially by leveraging N-best lists and constrained decoding for more robust performance.*
   [Detailed Resource (PDF)](./Papers/END-TO-END%20SPEECH%20RECOGNITION%20CONTEXTUALIZATION%20WITH%20LARGE.pdf)

4. **[Lost in the Middle: How Language Models Use Long Contexts](./summaries/Lost_in_the_Middle_How_Language_Models_Use_Long_Contexts.md)**
   *This research investigates the in-context learning capabilities of OpenAI's Whisper ASR models, introducing Speech-based In-Context Learning (SICL) to adapt models at test-time with minimal examples, leading to notable Word Error Rate reductions in dialectal speech.*
   [Detailed Resource (PDF)](./Papers/Lost%20in%20the%20Middle_%20How%20Language%20Models%20Use%20Long%20Contexts.pdf)

--- End of content ---

## Whisper Model
The Hugging Face OpenAI Whisper space provides an interactive web-based demonstration of OpenAI's Whisper model for automatic speech recognition (ASR) and speech translation. Users can upload or record audio, or provide YouTube links, to convert speech to text (transcription) or translate it into English. The underlying Whisper model, often `openai/whisper-large-v3`, is a state-of-the-art Transformer-based model known for its robustness to noise, multilingual capabilities, and strong performance across various languages and accents.

[Hugging Face Whisper Space](https://huggingface.co/spaces/openai/whisper)
[Whisper Large v3 Model Card](https://huggingface.co/openai/whisper-large-v3)


## How it will work 

Since all the **AI models (including Whisper Large V3)** run on your **phone**, you just need a **lightweight controller** for the glasses that handles sensors, mic, display, and sends/receives data to the phone.

Let’s break this down clearly 👇

---

## 🧠 Your Smart Glasses Architecture

```
        ┌───────────────────────────────┐
        │          Smartphone           │
        │-------------------------------│
        │  - Runs Whisper Large V3      │
        │  - Runs 2 other AI models     │
        │  - Handles all inference      │
        │  - Sends results (text/audio) │
        │  - Powers via battery         │
        └──────────┬────────────────────┘
                   │ (USB-C / Wi-Fi / BLE)
                   ▼
        ┌───────────────────────────────┐
        │     Radxa ZERO 3W / Pi Z2W    │
        │-------------------------------│
        │  - Mic / camera interface     │
        │  - Buttons / sensors / display│
        │  - Sends data to phone        │
        │  - Receives output            │
        └───────────────────────────────┘
```

---

## 🔌 Which Board to Use (Since Processing Is Offloaded)

If your phone does *all the AI work*, you just need something:

* **Tiny**
* **Low power**
* **Good wireless connection**
* **Capable of handling sensors & streaming audio/video**

### 🏆 Recommendation: **Radxa ZERO 3W**

Here’s why it wins in your scenario:

| Feature                        | Why It Matters                                       |
| ------------------------------ | ---------------------------------------------------- |
| **Wi-Fi 6 + BT 5.4**           | Stable, low-latency link for streaming to your phone |
| **1–8 GB RAM options**         | Lets you buffer audio/video or run small utilities   |
| **USB-C OTG**                  | Direct USB-C link to your phone (acts as accessory)  |
| **Super small**                | Same size as Pi Zero 2 W                             |
| **Runs Debian/Ubuntu/Android** | Easy to code (Python, C++, Node.js, etc.)            |
| **More powerful GPIO & I/O**   | For mic arrays, small cameras, buttons, etc.         |

> 🔋 Bonus: It’s still efficient — around **2–6 W** — easy to power with a slim 5 V Li-ion pack.

---

## 🧩 How to Connect to Your Phone

You have 3 solid options depending on how “tethered” you want the setup to look:

### 1️⃣ **USB-C Cable (Best latency, most reliable)**

* Phone provides power **and** data.
* Radxa acts as a “USB gadget” (like an external mic/camera or HID device).
* Ideal for low-latency audio → Whisper → response loop.

📱 *Looks neat with a flat, flexible USB-C cable along the temple.*

---

### 2️⃣ **Wi-Fi 6 Direct Connection (wireless mode)**

* Radxa connects to your phone hotspot or Wi-Fi Direct.
* You run a lightweight server on the phone (FastAPI / Node / Flutter backend).
* Radxa streams mic/audio → server → AI → back to Radxa display/speaker.

⚡ *Good balance of freedom and simplicity.*

---

### 3️⃣ **Bluetooth 5.4**

* Simpler for small data (speech commands, control signals).
* But not ideal for continuous audio streaming due to limited bandwidth.

🎤 *Best for voice triggers or button-based commands.*

---

## 🧠 How the Workload Splits

| Task                           | Device                           |
| ------------------------------ | -------------------------------- |
| Audio Capture                  | Radxa                            |
| Audio Preprocessing (optional) | Radxa                            |
| Audio Transmission             | Radxa → Phone                    |
| Whisper Large (STT)            | Phone                            |
| Text/Command AI                | Phone                            |
| Display / Feedback             | Radxa (e.g., OLED, LEDs, buzzer) |

---

## 💡 TL;DR

* ✅ Use **Radxa ZERO 3W** — perfect balance of size, power, and wireless capability.
* 🚫 Pi Zero 2 W is okay but slower, older Wi-Fi, and less future-proof.
* 🔌 Connect via USB-C or Wi-Fi Direct to your phone.
* 📱 Let the **phone handle all AI** (Whisper, vision, LLM, etc.).
* 🕶️ The Radxa becomes your **wearable I/O bridge**, not a compute node.

---

Would you like me to design a **clean wiring + connection diagram** (phone ↔ Radxa ↔ mic/display/buttons) showing how it can fit inside a smart-glass setup or a small neck module? It can help you visualize exactly where each part goes and how to route cables neatly.
