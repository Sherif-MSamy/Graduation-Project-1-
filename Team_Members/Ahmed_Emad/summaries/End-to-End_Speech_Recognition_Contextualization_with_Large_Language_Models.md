# Detailed Summary of "End-to-End Speech Recognition Contextualization with Large Language Models"

This paper introduces a novel method called "Speech LLaMA" for contextualizing speech recognition models by incorporating Large Language Models (LLMs).

## Introduction

The authors highlight the exceptional performance and generalization capabilities of LLMs, noting their potential to enhance Automatic Speech Recognition (ASR) by leveraging contextual information beyond audio. Traditional ASR contextualization methods are limited to phrases or words, often require specific architectural changes, and may only influence the decoder. Speech LLaMA addresses these limitations by casting speech recognition as a mixed-modal language modeling task, using a pretrained LLM to complete transcriptions in a decoder-only fashion by prepending textual context as a prompt alongside audio tokens.

## Methodology (Experimental Setup)

The Speech LLaMA model comprises an audio encoder and a text decoder, which is a pretrained 7B LLaMA (v1). Low-Rank Adapters (LoRa) are added to the LLaMA's self-attention layers, allowing for fine-tuning with only 30 million trainable parameters while keeping the main LLM parameters frozen. The audio encoder uses Conformer blocks and is pretrained with Connectionist Temporal Classification. The system is trained on an in-house dataset of de-identified public videos, augmented with speed perturbation and background noise. Evaluation uses Word Error Rate (WER) and a specific Rare WER for less frequent words. Textual context, derived from video titles and descriptions, is tokenized and prepended to the input, limited to 50 tokens. A 1 billion parameter transformer-based RNN-T system, trained on significantly more data and using WFST biasing, serves as the baseline.

## Results

Speech LLaMA demonstrates significant performance improvements. Without contextual information, it achieves an 11.70% WER, a 5.2% relative reduction compared to the RNN-T baseline's 12.34% WER, despite the baseline being trained on 25 times more data. When incorporating context during training and evaluation, Speech LLaMA achieves an 11.22% WER, representing a 6% WER reduction and a 17% relative improvement in Rare WER over the contextualized RNN-T model. Ablation studies reveal the model's robustness to contextual noise and its ability to effectively copy words from context. Both causal and full masking for context showed marginal differences, and the decoder-only approach performed comparably to a cross-attention encoder-decoder model, validating its viability.

## Conclusion

The paper concludes that this work presents the first successful utilization of pretrained LLMs for end-to-end contextualized speech recognition. The simple decoder-only architecture effectively conditions ASR output on unstructured text, outperforming a strong RNN-T baseline and demonstrating superior context utilization. Future work will focus on extending these methods to longer contexts and other modalities.
