
# Context In AI Models

## What is “Context” in Models?

**Context** refers to additional information surrounding the input that can help interpret it correctly. This can be:

* Earlier parts of the conversation or document
* Domain knowledge (vocabulary, entities)
* Metadata (speaker, style, topic)
* Accompanying modalities (audio, phonemes, etc.)

🔹 **Context window** = the span of input the model can attend to at once (number of tokens or time duration).
If something is outside the window, the model “forgets” it unless special mechanisms are used.

🔹 **In-context learning** = the model learns from examples given in the prompt (without retraining) to figure out what to do.

---

## Why Context Helps

* **Disambiguation**
  Words that sound similar or are ambiguous are resolved better if you know what came before or what the topic is.

* **Consistency**
  Maintains references, style, and speaker identity across long text.

* **Correction of ASR errors**
  Many errors are local (e.g., hearing *“meet”* instead of *“meat”*) but correcting them requires knowing whether the context makes sense.

* **Rare words / Named Entities**
  If a rare term appears once, remembering it helps—the model should stick to it in later parts.

---

## How Models Incorporate Context

| Technique                                    | How It’s Implemented                             |
| -------------------------------------------- | ---------------------------------------------------------------- |
| **Retrieval-based context**                  | Keep a datastore of previously seen text or documents; retrieve relevant context (similar sentences or topics) to feed into the model. *Example: kNN retrieval.* |
| **Sliding windows / chunking**               | For long transcripts, process in overlapping “chunks” so some context is shared. Helps preserve coherence. Used in *Chain of Correction*.                        |
| **Multi-hypothesis lists (N-best, lattice)** | Instead of giving only the top ASR output, provide multiple possible outputs; the correction model / LLM chooses which variant fits best.                        |
| **Multimodal signals**                       | Use phoneme information or acoustic features along with text, to reduce phonetic ambiguity. *Example: PMF-CEC with phoneme-augmented fusion.*                    |
| **Error detection + selective correction**   | First detect likely mistakes, then only apply correction where confidence is low, to avoid overcorrection.                                                       |
| **Language model / LLM integration**         | Use pretrained LMs or LLMs either as rescoring modules, or full text correction models; combining ASR output with contextual understanding.                      |

---

## Why Context Matters in ASR

**Without context:**

> Audio: *“I need to book a flight to Rome.”*   
> Raw ASR: *“I need to cook a light to roam.”*

**With context (language model + domain knowledge):**

> ✅ *“I need to book a flight to Rome.”*
