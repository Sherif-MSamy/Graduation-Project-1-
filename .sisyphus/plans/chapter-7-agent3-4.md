# Plan: Chapter 7 - Agent 3 & 4 Execution

## Objective
Execute the Reference Reviewer & Citation Enforcer (Agent 3) and Figure & Chart Integrator (Agent 4) tasks for Chapter 7 of the "Deaf-Mute Assistance Device" book.

## TODOs
- [ ] **Agent 3 - References**: Read `Theoretical/References/2nd/` files and extract BibTeX keys.
- [ ] **Agent 3 - Citations**: Replace all `\cite{PLACEHOLDER-...}` placeholders in Chapter 7 with the appropriate BibTeX keys from `References/2nd/`. Append any missing entries to `references.bib` (without editing existing entries). Ensure every future work subsection has at least one citation.
- [ ] **Agent 4 - Chart Creation (Bidirectional Diagram)**: Write a Python script (`Theoretical/Charts/2nd/ch7-chart-bidirectional-diagram.py`) using `matplotlib` to draw a conceptual block diagram of the bidirectional system (ASR branch and SLR branch), as specified in the Master Brief. Run it to generate `ch7-chart-bidirectional-diagram.png`.
- [ ] **Agent 4 - Chart Creation (Roadmap)**: Write a Python script (`Theoretical/Charts/2nd/ch7-chart-future-roadmap.py`) using `matplotlib` to draw a Gantt-style roadmap of the four future work directions. Run it to generate `ch7-chart-future-roadmap.png`.
- [ ] **Agent 4 - Figure/Chart Integration**: Replace `% CHART NEEDED: ch7-chart-bidirectional-diagram` and `% CHART NEEDED: ch7-chart-future-roadmap` placeholders in Chapter 7 with `\includegraphics` using paths like `../Charts/2nd/filename`.
- [ ] **Compile Check**: Ensure the document compiles flawlessly with `pdflatex`.
- [ ] **Final Check**: Ensure zero placeholders remain.
