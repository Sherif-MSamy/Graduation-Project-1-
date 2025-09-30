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
1. **[ASR Error Correction using Large Language Modelsst](./Papers/ASR%20Error%20Correction%20using%20Large%20Language%20Modelsst.pdf)**

2. **[Can Whisper perform speech-based in-context learning](./Papers/Can%20Whisper%20perform%20speech-based%20in-context%20learning_.pdf)**

3. **[Whisper paper (openAI)](./Papers/whisper%20Paper(openAI).pdf)**

