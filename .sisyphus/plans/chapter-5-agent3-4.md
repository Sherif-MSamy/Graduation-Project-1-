# Plan: Chapter 5 - Agent 3 & 4 Execution

## Objective
Execute the Reference Reviewer & Citation Enforcer (Agent 3) and Figure & Chart Integrator (Agent 4) tasks for Chapter 5 of the "Deaf-Mute Assistance Device" book. Fix any LaTeX syntax errors introduced by Agent 2.

## TODOs
- [ ] **Fix LaTeX Syntax**: Fix `</{tabular}` to `\end{tabular}` on line 994. Ensure the file compiles.
- [ ] **Agent 3 - References**: Read `Theoretical/References/2nd/` files and extract BibTeX keys.
- [ ] **Agent 3 - Citations**: Replace all `\cite{PLACEHOLDER-...}` placeholders in Chapter 5 with the appropriate BibTeX keys. Append new entries to `references.bib` (without editing existing entries).
- [ ] **Agent 4 - Chart Creation**: Create the 5 requested charts as standalone PNG/PDF files in `Theoretical/Charts/2nd/` using Python (`matplotlib/seaborn`).
  - `ch5-chart-wer-comparison`
  - `ch5-chart-accuracy-comparison`
  - `ch5-chart-training-loss`
  - `ch5-chart-latency-benchmark`
  - `ch5-chart-confusion-matrix`
- [ ] **Agent 4 - Figure/Chart Integration**: Replace `% CHART NEEDED` and `% FIGURE NEEDED` placeholders in Chapter 5 with `\includegraphics` using paths like `../Charts/2nd/filename` and `../Figures/2nd/filename`.
- [ ] **Compile Check**: Ensure the document compiles flawlessly with `pdflatex`.
- [ ] **Final Check**: Ensure zero placeholders remain.
