# Graduation Project Proposal: Ṣawṭ – صَوْتْ

## Project Overview

- **Project Name:** Ṣawṭ – صَوْتْ: A wearable solution that bridges communication by converting speech into real-time subtitles.
- **Supervisor:** Dr. Sabah Saad, Dr. Essam Aloleimi
- **Team Members:**
  1. Sherif Mostafa Samy Ahmed
  2. Ahmed Emad El-Sayed Ragab
  3. Maryam Alsayed Menshawi
  4. Omar Mohamed Adel Mostafa
  5. Salma Gamal Saadon
- **Contact Emails:**
  - `sherif414190@feng.bu.edu.eg`
  - `ahmed403351@feng.bu.edu.eg`
  - `mariem435101@feng.bu.edu.eg`
  - `mohamed21@feng.bu.edu.eg`
  - `salma414216@feng.bu.edu.eg`

---

## 1. Summary

The Ṣawṭ – صَوْتْ project aims to design and develop wearable smart glasses that provide real-time transcription of spoken Egyptian Arabic into subtitles. Featuring a discreet OLED display and a sophisticated microphone array, the glasses will leverage state-of-the-art Automatic Speech Recognition (ASR) to deliver accurate, low-latency translations. This system is designed to empower individuals with hearing impairments by enhancing their ability to engage in conversations naturally.

**Future Work:** The project scope may be extended in the future to include smart gloves equipped with sensors to capture and translate sign language into audible speech, creating a complete bidirectional communication system.

---

## 2. Problem Statement

Individuals with hearing impairments face significant communication barriers in environments dominated by spoken language. Existing solutions like hearing aids or standard speech-to-text applications often fall short, failing to provide accurate, real-time transcriptions, especially in noisy settings or with regional dialects like Egyptian Arabic. Many ASR tools are not optimized for Arabic dialects, leading to poor transcription quality. This creates a pressing need for a portable, real-time solution that can accurately transcribe spoken Egyptian Arabic in various environments, fostering seamless communication for the hearing-impaired.

---

## 3. Expected Challenges

- **ASR in Noisy Environments:** Achieving high transcription accuracy in dynamic and noisy settings is a primary challenge, as noise can significantly degrade performance.
- **Dialect Variability:** Egyptian Arabic possesses a unique structure and vocabulary distinct from Modern Standard Arabic. Training an ASR system will require specialized datasets and fine-tuning.
- **Hardware Integration:** Developing a lightweight, comfortable, and durable wearable device with the necessary components (microphone array, OLED display, power source) at a reasonable cost is a significant technical hurdle.
- **Real-Time Processing Latency:** Ensuring that speech-to-text transcription is delivered with near-zero latency is crucial for natural, real-time interaction.

---

## 4. Proposed Solution

To address these challenges, the system will:

- **Leverage Advanced ASR Models:** Utilize state-of-the-art ASR techniques, specifically fine-tuned on Egyptian Arabic datasets, to ensure high-accuracy speech-to-text transcription.
- **Implement Noise-Canceling Technology:** Employ advanced noise-detection algorithms and microphone array processing to enhance ASR performance in dynamic and noisy environments.
- **Offer Multilingual Support:** Allow users to select from a range of translation options, providing subtitles in multiple languages to serve a wider user base.
- **Focus on Wearable Design:** Create a lightweight, ergonomic frame for the glasses with an integrated OLED display. The design will prioritize comfort and usability for everyday, real-world communication scenarios.

**Future Integration: Sign Language Recognition:**
- As a future extension, we plan to develop wearable, sensor-based gloves (IMU and flex sensors) to capture sign language gestures. A lightweight recognition model, likely running on a connected smartphone, would convert these gestures into text and then into audible speech via Text-to-Speech (TTS) technology.

---

## 5. Competitors & Existing Literature

- **Google AR Glass (GoC):** While explored for real-time transcription, it lacks features tailored specifically for hearing impairments and dialect-specific support. ([Link](https://blog.google/products/hardware/glass-enterprise-edition-2/))
- **XRAI Glass:** An AI-powered app that provides real-time subtitles and translation for smart glasses. ([Link](https://xrai.glass/))
- **TranscribeGlass:** A commercial smart glasses product offering instant subtitles, even in noisy environments. ([Link](https://transcribeglass.com/))

---

## 6. Desired Outcome

The primary goal is to develop a fully functional prototype of the Ṣawṭ – صَوْتْ Real-Time Subtitle Glasses that:

1.  **Accurately** transcribes spoken Egyptian Arabic into real-time subtitles with minimal latency.
2.  **Effectively** handles noisy environments through microphone array processing and noise-cancellation.
3.  **Supports** translation into multiple languages, enabling users to access subtitles in their preferred language.
4.  **Provides** an affordable, ergonomic, and easy-to-use wearable system that enhances accessibility for the hearing-impaired.

---

## 7. Learning Objectives

- **ASR Optimization for Dialects:** Train and optimize ASR systems for Egyptian Arabic, including data collection and model fine-tuning.
- **Noise-Filtering Technologies:** Investigate advanced noise reduction and cancellation techniques to improve transcription quality.
- **Hardware Design for Wearables:** Gain knowledge of compact hardware integration for microphones, displays, and power sources to create a comfortable and efficient device.
- **Mobile App Integration:** Explore best practices for mobile application development to handle real-time processing, subtitle display, and translation.

---

## 8. Expected Tools & Technologies

- **Speech Recognition:** Google Speech-to-Text API, OpenAI Whisper, or custom-trained ASR models.
- **Machine Learning Frameworks:** TensorFlow, Keras, or PyTorch for ASR model training and deployment.
- **Signal Processing:** Python/NumPy for feature extraction and embedded preprocessing libraries for sensor data handling.
- **Mobile Development:** Android Studio (Java/Kotlin), Swift (iOS), or a cross-platform framework like Flutter to build the mobile app interface.
- **Embedded Systems:** Microcontrollers (e.g., ESP32-S3) and single-board computers (e.g., Raspberry Pi) for integrating the OLED display, microphone array, and Bluetooth communication.
- **3D Design Software:** SolidWorks or AutoCAD for designing the physical frame of the glasses.
- **Cloud Services (Optional):** Google Cloud, AWS, or Azure for scalable speech recognition and translation services.

---

## 9. Project Schedule & Time Plan

- **Phase 1: Research & System Design (1 Oct 2025 – 31 Oct 2025) – 1 Month**
  - Research state-of-the-art ASR models and noise cancellation techniques.
  - Finalize hardware component selection (microcontroller, display, microphones).
  - Define the detailed system architecture and data flow (device -> phone -> cloud).
  - Source and begin curating Egyptian Arabic speech datasets.

- **Phase 2: Core ASR Model Development (1 Nov 2025 – 31 Dec 2025) – 2 Months**
  - Preprocess and clean the collected speech datasets.
  - Train or fine-tune the ASR model on the Egyptian Arabic dataset.
  - Develop and benchmark noise-filtering algorithms.
  - Test the initial model for accuracy and latency on a development machine.

- **Phase 3: Hardware Prototyping & Firmware (1 Jan 2026 – 28 Feb 2026) – 2 Months**
  - Design and 3D print the initial version of the glasses frame.
  - Assemble the electronic components and create the first hardware prototype.
  - Develop firmware for the microcontroller to handle audio capture, and communication.
  - Establish a stable Bluetooth/Wi-Fi communication link with a test application.

- **Phase 4: Mobile App & System Integration (1 Mar 2026 – 15 Apr 2026) – 1.5 Months**
  - Develop the user-facing mobile application (UI for settings, language selection).
  - Integrate the ASR model into the mobile application.
  - Connect the hardware prototype to the mobile app for end-to-end data flow.
  - Implement the final subtitle display logic on the glasses.

- **Phase 5: Testing, Optimization & Finalization (16 Apr 2026 – 31 May 2026) – 1.5 Months**
  - Conduct real-world testing with users in various environments (quiet, noisy).
  - Gather feedback to optimize transcription accuracy, latency, and hardware ergonomics.
  - Refine the hardware design and mobile app UI based on user feedback.
  - Prepare the final project report, documentation, and presentation.

---

## 10. Projected Team and Resource Requirements

### A. Team
- **Project Manager / Team Lead:** 1 member to oversee the project timeline, tasks, and integration.
- **Hardware Specialist:** 2 members dedicated to component selection, circuit design, and physical prototype assembly.
- **Software / ML Specialist:** 2 members focused on ASR model training, mobile app development, and system integration.
- **All members** will be involved in research, testing, and documentation.

### B. Resource Requirements
- **Hardware Components:**
  - Microcontrollers (e.g., ESP32-S3) and/or Single-Board Computers (e.g., Raspberry Pi Zero 2 W)
  - High-resolution OLED or Micro-LED displays
  - Digital MEMS microphone arrays
  - Rechargeable Li-Po batteries and power management circuits
  - 3D printing filament (e.g., PLA, PETG) for prototyping custom frames
  - Miscellaneous electronics (PCBs, wiring, passive components)
- **Software & Services:**
  - **IDE:** Android Studio, VS Code, PlatformIO
  - **ML Frameworks:** TensorFlow or PyTorch
  - **3D Design:** SolidWorks, Fusion 360, or similar CAD software for enclosure design
  - **Cloud Services (Optional):** Credits for AWS, Google Cloud, or Azure for potential off-device model training and API usage.
- **Datasets:**
  - Access to publicly available Arabic speech corpora.
  - Budget/plan for curating a custom dataset of Egyptian Arabic if required.