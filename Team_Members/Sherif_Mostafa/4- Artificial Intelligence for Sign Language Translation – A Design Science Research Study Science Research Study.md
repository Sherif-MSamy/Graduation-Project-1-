## 4- Artificial Intelligence for Sign Language Translation – A Design Science Research Study

### Summary

This paper presents a design science research study on an AI-based sign language translator. The goal is to support people with hearing inabilities by enabling them to participate in economic, social, political, and cultural life. The authors developed a machine learning pipeline and a software-based translator capable of recognizing sign language based on over 500 data points from gestures and converting them into textual representations. The system is instantiated for an emergency call with over 200 phrases. The paper discusses the research background, the design and development of the artifacts, and the evaluation of the system. The authors also derive a set of content-related and technical lessons learned from the project.

### Mind Map

```mermaid
mindmap
  root((AI for Sign Language Translation))
    (Research Problem)
      - Lack of inclusive solutions for deaf people
      - Communication barriers in daily life and emergencies
    (Research Approach)
      - Design Science Research (DSR)
      - Multi-year project
      - Artifacts: ML pipeline and sign language translator
    (Artifacts)
      - **Machine Learning Pipeline**
        - Data preparation (video clips and transcripts)
        - Data preprocessing (pose detection with MediaPipe)
        - Model training (Transformer Neural Network)
        - Data augmentation
      - **Sign Language Translator**
        - Web application
        - Real-time gesture and sign recognition
        - Textual output
    (Demonstration & Evaluation)
      - Emergency call scenario
      - Dataset of over 200 phrases
      - Evaluation metrics: loss, BLEU, TER, chrF
    (Lessons Learned)
      - **Content-related**
        - Need for multi-modal communication (signs, finger alphabet, text)
        - Evolution of sign language
        - Appearance of users (e.g., face masks)
      - **Technical**
        - Different styles of language for different domains
        - Dependency on large and complex data
    (Implications)
      - Practical impact on society (supporting deaf people)
      - Contribution to research on AI for social good
      - Adaptable pipeline and prototype for various applications
```
