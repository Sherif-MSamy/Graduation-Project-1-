| Comparison Point | 25. AI FOR SIGN LANGUAGE TRANSLATION (DSR) | 26. REAL-TIME BIDIRECTIONAL SLT VIA ML | 27. SIGN LANGUAGE TRANSLATION: A SURVEY | 28. CONTINUOUS SL RECOGNITION AND INTENDED SPEECH | 29. REAL-TIME SL TO SPEECH VIA CNN/GESTURE |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Publication Date** | 2023 | Undated (Volume 13, Issue 05) | 15 June 2023 | 13 July 2023 | 2025/05/07 |
| **Publishers / Venue** | Communications of the Association for Information Systems | International Journal of Engineering Research & Technology (IJERT) | Electronics | Sensors | International Journal of Innovative Science and Research Technology |
| **Primary Goal** | Design and implement an AI-based Sign Language Translator using a Design Science Research (DSR) approach. | Propose a real-time, bidirectional SL translator using ML and Computer Vision to bridge communication gaps. | Summarize and classify the research progress, methods, and challenges in Sign Language Translation (SLT). | Develop a method for continuous Sign Language Recognition (CSLR) and translation into text with intonation markup for Kazakh. | Design and deploy a user-friendly, real-time ASL-to-Speech interpretation framework using CNNs and gesture recognition. |
| **Is a Survey/Review** | **False** (Design Science Research Study) | **False** | **True** (Core Topic) | **False** | **False** |
| **Focuses on Bidirectional Translation** | **True** (SL to Text, and vice versa) | **True** | **True** | **False** (SL to Text/Speech) | **False** (SL to Speech/Text) |
| **Real-Time / Low-Latency Focus** | **True** (System goal: real-time in emergency calls) | **True** (Core Topic) | **False** | **True** (Real-time gesture recognition focus) | **True** (Core Topic: Real-Time) |
| **Uses Transformer Architecture** | **True** (Adapted TNN structure) | **True** (Uses Transformer networks for temporal sequence modeling) | **True** (Transformer-based framework is a key topic) | **False** (Uses LSTM model) | **False** (Uses CNNs) |
| **Key Deep Learning Method** | Transformer Neural Networks (TNNs) | CNN-LSTM / Transformer | Classification of existing models (CNNs, RNNs, Transformers, etc.) | LSTM (1024-unit) | Convolutional Neural Networks (CNNs) |
| **Specific Language/Dialect** | Unspecified (Focus on deaf people's needs) | Unspecified (Focus on ASL gestures) | General/Various SLs (Focuses on DGS) | **Kazakh** Sign Language | **American Sign Language (ASL)** |
| **Key Novelty/Feature** | DSR methodology and a robust ML pipeline for training evolving SL models. | Bidirectional (Sign-to-Text/Speech and Text-to-Sign) with real-time performance. | Classification of SLT literature into 3 types: improving SLR, improving network structure, and settling data scarcity. | Integration of CSLR with **NLP and an Intonation Variation Model** for Kazakh-language speech synthesis. | Uses CNNs/MediaPipe for high-accuracy ASL gesture recognition in a low-cost, real-time system. |

## Smart Gloves VS Camera based

| Aspect | Sensor-Based Gloves | Camera-Based Systems |
|--------|----------------------|----------------------|
| **Accuracy** | High for hand movements | Moderate to high depending on algorithm |
| **Portability** | High | Moderate |
| **Privacy** | High | Moderate |
| **Cost** | Higher | Lower |
| **User Comfort** | Moderate | High |
| **Environmental Robustness** | High | Moderate |

## Required Components

### Hardware
- Flex sensors, accelerometers, gyroscopes, IMU sensors
- Microcontroller (Arduino, ESP32, or Raspberry Pi)
- Bluetooth/WiFi communication module
- Rechargeable battery

### Software
- Signal processing algorithms
- Machine learning models for gesture recognition
- Translation engine for speech synthesis

## Practical Assessment

**Camera-based systems are generally more practical** for most applications due to user comfort, hygiene, scalability, and cost-effectiveness. However, sensor-based gloves excel in privacy-sensitive environments and high-precision applications. The best choice depends on specific use case requirements.
