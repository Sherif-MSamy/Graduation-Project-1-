## 3- Sign Language Translation - A Survey of Approaches and Techniques

### Summary

This paper provides a survey of the research progress in sign language translation (SLT). It introduces the background of SLT and its four subtasks: sign2gloss2text, sign2text, sign2(gloss+text), and gloss2text. The paper distills the basic mode of SLT and introduces the transformer-based framework. It also analyzes the main challenges of SLT, such as the scarcity of data resources, and proposes possible directions for future development. The paper classifies the literature into three types: improving the accuracy of Sign Language Recognition (SLR), improving the performance of SLT through different models, and addressing the scarcity of data resources.

### Mind Map

```mermaid
mindmap
  root((Sign Language Translation Survey))
    (Introduction)
      - Sign language as a visual language
      - Communication barrier between DHH and non-DHH people
      - Difference between SLR and SLT
    (SLT Frameworks)
      - **sign2gloss2text (S2G2T)**
      - **sign2text (S2T)**
      - **sign2(gloss+text) (S2(G+T))**
      - **gloss2text (G2T)**
    (Basic SLT Framework)
      - Encoder-decoder architecture
      - Spatial and word embedding layers
      - Tokenization layer
      - Transformer framework
    (Literature Review)
      - **Improving SLR Performance**
        - Capturing global visual semantic information
        - Temporal semantic pyramid model
        - Hierarchical fusion model
      - **Improving Translation Performance**
        - DeepASL system
        - Hybrid framework for sequence encoding
        - Connectionist temporal fusion (CTF)
      - **Solving Data Scarcity**
        - Backtranslation
        - Data augmentation
        - Transfer learning
        - Generative models
    (Datasets & Metrics)
      - **Datasets**
        - RWTH-PHOENIX-Weather-2014T
        - CSL-Daily
        - ASLG-PC12
        - Spreadthesign-Ten (SP-10)
      - **Metrics**
        - WER, Acc, Recall (for SLR)
        - BLEU, ROUGE, METEOR, CIDEr (for SLT)
    (Challenges & Future Directions)
      - Scarcity of dataset resources
      - Difficulty of obtaining high-quality SLT resources
      - Fine-tuning deep neural network models
      - Introducing data resources from other fields
      - Using generative models
```
