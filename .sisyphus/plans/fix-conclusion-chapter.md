# Plan: Fix Conclusion Chapter Location and Numbering

## Objective
The Conclusion chapter was incorrectly placed after `\appendix`, making it appear as Appendix C instead of a normal chapter. Additionally, since there is no Chapter 6, the Conclusion should be Chapter 6, not Chapter 7.

## TODOs
- [ ] **Move Conclusion Chapter**: Extract the entire Conclusion chapter block (from `% ============================================================` for Chapter 7 to the end of the file, just before `\end{document}`).
- [ ] **Insert Before Appendices**: Insert the extracted Conclusion chapter immediately before `% --- Back Matter ---` (which precedes `\bibliographystyle` and `\appendix`).
- [ ] **Renumber to Chapter 6**: In the comment headers and any text that refers to "Chapter 7", change it to "Chapter 6". Optionally, rename labels `ch7` to `ch6` for consistency, but the LaTeX `\chapter{Conclusion}` command will automatically number it as Chapter 6 since it follows Chapter 5.
- [ ] **Check Citations**: Ensure that all citations in the Conclusion are valid and no `PLACEHOLDER` citations remain.
- [ ] **Compile**: Run `pdflatex` to ensure the document compiles without errors and that the Conclusion now appears as Chapter 6 in the Table of Contents, before the References and Appendices.
