# Plan: Fix Table Formatting and Captions

## Objective
Fix table formatting and caption positions in `Theoretical/Book/Deaf-Mute-Assistance-Device.tex`.

## Tasks
- [ ] Parse `Deaf-Mute-Assistance-Device.tex` and find the table with the caption "Power consumption and estimated battery life under different operating modes...".
- [ ] For that table, wrap the `\begin{tabular}...\end{tabular}` block inside `\resizebox{\textwidth}{!}{% ... }` so it fits on the page.
- [ ] For ALL tables and figures in the document, move their `\caption{...}` and `\label{...}` declarations to the BOTTOM of the environment (i.e., immediately before `\end{table}` or `\end{figure}`). Currently, table captions are often at the top. The user explicitly requested they be placed below the tables and figures.
- [ ] Recompile the document using `pdflatex` to ensure no syntax errors were introduced and that the output is correct.
