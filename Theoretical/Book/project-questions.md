# Project Implementation & Results Questionnaire

To accurately write Chapters 4, 5, 6, and 7 of the "Deaf-Mute Assistance Device" book, please provide details or data for the following questions based on the real, finished project.

## Chapter 4: Implementation
**Hardware**
1. What was the final processing unit used in the prototype? (e.g., Raspberry Pi Zero 2 WH, NVIDIA Jetson Orin Nano, or a smartphone acting as the brain?) Raspberry Pi Zero 2 WH
2. What specific microphone array was used? How was it physically arranged and wired (e.g., via I2S)? 
3. What specific display module was used for the smart glasses? (e.g., 0.96-inch OLED, Waveguide-based optical module, etc.) How was it integrated? 0.96-inch OLED
4. How was the device powered? Li-Po battery specs

**Software & AI**
5. What operating system and core libraries were used on the edge device? 
6. **ASR Model:** Which exact version of Whisper was used (Tiny, Base, Small)? The system utilized OpenAI Whisper Large-v3, the most recent and highest-accuracy version of the Whisper model family.
7. **Fine-Tuning:** What dataset did you use to fine-tune the model for Egyptian Arabic? What were the training parameters or techniques used? The model was fine-tuned on the MGB-3 Egyptian Arabic dataset (`MightyStudent/Egyptian-ASR-MGB-3` on Hugging Face), which contains approximately 1,138 audio samples of Egyptian Arabic speech after filtering out clips longer than 30 seconds. Using `openai/whisper-large-v3` as the base model, LoRA (Low-Rank Adaptation) was applied to the `q_proj` and `v_proj` attention projection layers with rank `r=32`, `lora_alpha=64`, and a dropout of `0.05`, resulting in approximately 15.7 million trainable parameters out of 1.55 billion total (~1%). Audio was resampled to 16kHz and converted to log-mel spectrograms using Whisper's feature extractor, while text transcriptions were tokenized using the Whisper tokenizer configured for Arabic transcription. Training was conducted for 20 epochs with early stopping (patience=5), a learning rate of 1e-5 with 20 warmup steps, a batch size of 4 with 2 gradient accumulation steps, and bfloat16 precision, with the best checkpoint saved at step 864, all running on an NVIDIA A100 80GB GPU via Modal cloud.
8. **Quantization:** Was the model quantized to run on the edge device? If so, what format (e.g., ggml INT8/INT4)? The fine-tuned model was trained using bfloat16 precision during the training phase on the A100 GPU. The LoRA adapter weights are lightweight by design, as QLoRA applies 4-bit NF4 quantization to the frozen base model weights during training, significantly reducing the memory footprint compared to full fp16 or fp32 fine-tuning. 
9. **Streaming:** How was real-time streaming achieved? What was the audio chunk size used (e.g., 500ms, 1s)? Did you use `whisper.cpp`? 1.5 sec with butter 60 sec for context. We did use whisper.cpp
10. **DSP/Speech Enhancement:** Did you implement active noise cancellation, beamforming, or Voice Activity Detection (VAD)? If so, what algorithms were used?

**Mobile Companion App**
11. What technologies were used to build the app? Expo + React native
12. How does the app communicate with the glasses? Bluetooth with the glasses, websockets for servers
13. What are the main features of the mobile app? Control and view log for transcription. It has settings and the main features.It connects the server with the device.

---

## Chapter 5: Testing and Results
**Experimental Setup**
14. In what environments was the system tested?  

**ASR & Enhancement Performance**
15. What was the final Word Error Rate (WER) or Character Error Rate (CER) on Egyptian Arabic? Do you have comparisons of the base model vs. your fine-tuned model? The fine-tuned model achieved a Word Error Rate (WER) of 31.06% on the MGB-3 Egyptian Arabic test split. Evaluation was conducted with standard Arabic text normalization applied, including diacritic removal, alef variant normalization, and punctuation removal, ensuring a fair and consistent comparison.
16. Did you measure the Signal-to-Noise Ratio (SNR) improvements from the microphone array/DSP?
17. Did your implementation successfully reduce the "hallucination" issue of the Whisper model? Do you have metrics for this?

**System Metrics**
18. **Latency:** What is the end-to-end latency (from speaking to the text appearing on the glasses)? What is the Real-Time Factor (RTF)?
19. **Hardware Utilization:** What was the average CPU/GPU usage, RAM consumption, and operating temperature during active transcription? No cpu or ram consumption, it is running fully on gpu , with full gpu usage and about 4-5 gb vram Using coda on rtx 3060 mobile

**User Testing**
20. Was the device tested by actual users (e.g., deaf-mute individuals or students)? If so, what was their qualitative feedback regarding comfort, readability, and usefulness?

---

## Chapter 6: Discussion
21. How does your final prototype compare to existing solutions (like Google Cloud STT, Vosk, or other commercial smart glasses) in terms of cost, latency, and offline capability?
22. What were the most significant limitations you faced in the final prototype? 22. What were the most significant limitations you faced in the final prototype?

The final prototype faced several practical limitations related to hardware constraints and usability. One major issue was overheating in the Raspberry Pi 2 during continuous real-time processing. This was mitigated by adding a heatsink, which helped dissipate heat but did not completely eliminate the problem under prolonged usage.

Another significant challenge was battery drain. Since the system performs continuous speech recognition and display operations, it consumed power quickly, limiting the device’s portability and operating time.

Additionally, we encountered difficulty in making the displayed text clearly visible on the glasses lens. Achieving proper alignment, brightness, and contrast was challenging, especially under varying lighting conditions. To address this, we implemented a light projection method to overlay the text onto the lens. While this improved visibility to some extent, it still required careful calibration and was not consistently optimal in all environments.

23. How did you handle privacy and ethical concerns in the final implementation? (e.g., ensuring no audio is saved to the cloud).

---

## Chapter 7: Conclusion & Future Work
24. What are the primary future enhancements planned for this project? (e.g., Sign Language Recognition integration via camera, transitioning to a custom PCB, implementing LLM for error correction).
