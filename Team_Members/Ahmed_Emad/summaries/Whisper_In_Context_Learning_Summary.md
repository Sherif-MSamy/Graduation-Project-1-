### Introduction

This paper investigates the in-context learning (ICL) capabilities of OpenAI's Whisper ASR models. The authors propose a novel approach called Speech-based In-Context Learning (SICL) for test-time adaptation. This method aims to improve the model's performance on specific tasks, such as recognizing different dialects, by providing it with a small number of spoken examples without the need for retraining. The study focuses on adapting Whisper to Chinese dialects to demonstrate the effectiveness of this approach.

### Methodology

The proposed SICL method involves feeding the Whisper model a few in-context examples—pairs of spoken words and their corresponding text labels—from a particular dialect or speaker. Unlike traditional ICL in text-based Large Language Models (LLMs), SICL requires separately feeding the audio to the model's encoder and the text labels to the decoder. The paper also explores a k-nearest-neighbors (kNN) technique to select the most relevant examples from a larger dataset based on their audio similarity to the speech being transcribed.

### Results

The experiments were conducted on two Chinese dialects, Chongqing and Guangzhou, using both a public (RASC863) and a private (iFLYTEK) dataset. The main findings are:

*   The SICL method consistently and significantly reduces the Word Error Rate (WER) for Whisper models of all sizes. On average, a relative WER reduction of 36.4% was achieved.
*   The performance of SICL improves as the number of in-context examples and the size of the Whisper model increase.
*   Using the kNN method to select examples is more effective than selecting them randomly, showing that the relevance of the examples is important.
*   The SICL approach is robust and can adapt to different types of speech (e.g., read speech vs. spontaneous conversation) and recording conditions.
*   The study found that language-level adaptation (adapting to a dialect) is more effective than speaker-level adaptation.

### Conclusion

The paper concludes that Whisper models have an inherent ability for in-context learning, which can be effectively utilized through the proposed SICL method. This approach offers a powerful and efficient way to adapt ASR models to new dialects or speakers at test time without needing to retrain the model. The authors suggest that future research could further explore the mechanisms behind SICL and apply it to a wider range of speech-related tasks.