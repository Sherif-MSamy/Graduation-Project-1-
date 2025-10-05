## 5- Glove-Based Classification of Hand Gestures for Arabic Sign Language Using Faster-CNN

### Summary

This paper proposes a smart glove for classifying hand gestures for Arabic Sign Language (ASL) using a Convolutional Neural Network (CNN). The glove is designed with flex sensors to collect a dataset of hand gestures, which is then used to train a 21-layer CNN. The dataset is classified with an average success rate of 95%. The paper describes the hardware implementation of the glove, the proposed CNN architecture, and the dataset creation process. The results show that the proposed system can classify ASL characters with a reasonable degree of accuracy.

### Mind Map

```mermaid
mindmap
  root((Glove-Based ASL Classification))
    (Hardware)
      - Smart glove with flex sensors
      - Potential divider circuit
    (Dataset)
      - Arabic Sign Language (ASL) gestures
      - Resistance and voltage measurements
      - Data augmentation (Actual, Normalized, Zero Referenced)
    (Neural Network)
      - **Convolutional Neural Network (CNN)**
        - 21 layers
        - 3x3 convolutions
        - Batch normalization
        - ReLU activation
        - Max pooling
        - Fully connected layer
        - Softmax layer
      - **Optimizer**
        - Stochastic Gradient Descent with momentum (SGDM)
    (Results)
      - 95% average classification accuracy
      - Loss decreases to less than 0.5
    (Conclusion)
      - The proposed system can classify ASL characters with high accuracy.
      - The use of a smart glove and a CNN is a viable approach for ASL recognition.
```
