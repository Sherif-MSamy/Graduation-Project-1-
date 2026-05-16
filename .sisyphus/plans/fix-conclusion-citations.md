# Plan: Fix Citations in Chapter 6 (Conclusion)

## Objective
The Conclusion chapter contains many placeholder-like citations (e.g., `wer-metrics-2024`, `assistive-tech-survey-2023`) that do not exist in `references.bib`, causing them to show up as `[?]`. We need to replace all of them with valid keys from `Theoretical/References/2nd/`.

## TODOs
- [ ] **Agent 3 - Enforce References**: Read the conclusion chapter in `Theoretical/Book/Deaf-Mute-Assistance-Device.tex`. Find all citations that are undefined.
- [ ] Replace each undefined citation with the closest matching real reference from `Theoretical/References/2nd/` (which are already added to `references.bib` or can be added).
  - e.g., use `radford2023robust` for Whisper metrics.
  - use `talafha2023nshot` for Arabic dialects.
  - use `wang2025systematic` for smart glasses surveys.
  - use `lugaresi2019mediapipe` for MediaPipe.
  - use `dettmers2024qlora` for quantization.
- [ ] **Compile**: Run `pdflatex`, `bibtex`, `pdflatex`, `pdflatex` to fully resolve all references.
- [ ] **Verify**: Ensure the compilation log has zero `Citation ... undefined` warnings.
