# Plan: Chapter 5 - Re-Work Cycle 1 (Agent 3 & 4)

## Objective
Fix the citation error flagged by Agent 5 in Chapter 5. Agent 5 found that `\cite{felcyn2022enhancing}` was used in Chapter 5 (line ~1001), but that citation points to a paper from `References/1nd/`. All citations in Chapter 5 MUST be from `Theoretical/References/2nd/` only.

## TODOs
- [ ] **Agent 3 Re-Work**: Edit `Theoretical/Book/Deaf-Mute-Assistance-Device.tex` around line 1001. Replace `\cite{felcyn2022enhancing}` with a suitable reference from `References/2nd/` (e.g., `samba2025speech` or `xi2024speech` or another valid key).
- [ ] **Agent 3 Re-Work**: Verify no other citations from `1nd/` were used in Chapter 5. (Only keys from `References/2nd/` should be used in the new text).
- [ ] **Agent 4 Re-Work**: Verify charts and figures are still correctly placed. (No changes expected, just a pass-through).
- [ ] **Compile**: Ensure `pdflatex` compiles cleanly.
- [ ] **Agent 5**: Re-Audit.
