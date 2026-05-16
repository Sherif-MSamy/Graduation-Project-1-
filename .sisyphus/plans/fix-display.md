# Plan: Fix Display Module References

## Objective
The user clarified that the project exclusively uses a 0.96-inch OLED display, not the 2.4-inch LCD. We need to completely remove references to the 2.4-inch LCD and replace them with the 0.96-inch OLED.

## TODOs
- [ ] **Chapter 4 (Implementation)**: Rewrite `\subsection{Display Module}` (around line 810). 
  - Keep the description of the 0.96-inch OLED.
  - Remove the paragraph discussing the 2.4-inch LCD as an alternative.
  - Remove the `\begin{figure}[H]` block containing `../Figures/2nd/2.4inch-LCD.jpg`.
  - Add a new `\begin{figure}[H]` block containing `../Figures/2nd/0.96inch-OLED.jpg`.
  - Provide detailed academic context surrounding the OLED figure.
- [ ] **Chapter 6 (Technical Specifications)**: Edit the Hardware Components table (around line 1633). 
  - Change `\textbf{Waveshare 2.4inch LCD Display Module TFT}: Small form-factor, 240x320 resolution...` to reflect the 0.96-inch OLED display (e.g., `\textbf{0.96-inch OLED Display}: High-contrast monochrome display, 128x64 resolution, I2C interface, ideal for low-power smart glasses integration.`).
- [ ] **Compilation Check**: Ensure the document compiles cleanly using `pdflatex`.