# Plan: Update Gantt Chart and Timeline

## Objective
Update the project timeline and Gantt chart to reflect the actual project development (spanning from September 2025 to May 2026, based on the git commit history), generate the new chart, and insert it into Appendix A of the book.

## TODOs
- [ ] **Create New Gantt Chart Script**: Create a Python script `Theoretical/Charts/2nd/create_gantt_chart_v2.py` that generates a horizontal bar chart (Gantt chart) using matplotlib. The timeline should be:
  - Planning & Github Setup: Sep 2025 - Nov 2025
  - Literature Survey & Research: Oct 2025 - Dec 2025
  - Hardware Design, Assembly & Iteration: Oct 2025 - May 2026 (Reflects BLE updates in May)
  - Core AI & DSP Development (Whisper, Noise Reduction): Dec 2025 - Apr 2026
  - Mobile App Development: Feb 2026 - May 2026
  - Testing & Validation: Mar 2026 - May 2026
  - Documentation & Book Writing: Dec 2025 - May 2026
- [ ] **Generate Image**: Run the python script to generate `Theoretical/Charts/2nd/updated_gantt_chart.png`.
- [ ] **Update Table in Appendix A**: Edit `Theoretical/Book/Deaf-Mute-Assistance-Device.tex` around line 1600 (in `\chapter{Project Timeline and Management}`). Update the timeline table to match the dates above.
- [ ] **Insert Gantt Chart in Appendix A**: Right after the table in Appendix A, insert a `figure` environment to include the newly generated Gantt chart:
  `\includegraphics[width=\textwidth]{../Charts/2nd/updated_gantt_chart.png}`
  Ensure it has a caption and label at the bottom.
- [ ] **Compile**: Run `pdflatex` to ensure the document compiles without errors.