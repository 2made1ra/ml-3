---
name: continue-lab
description: >-
  Resume the lab of the current lab-N branch in a fresh Codex chat. Use when the user says «продолжаем лабу», «дальше по лабе» or requests $continue-lab.
---

# $continue-lab

Read the current branch with `git branch --show-current`.

- On `lab-N`, follow `.agents/skills/lab-flow/SKILL.md` for lab N. Run its read-only state helper once. Start with the current stage's «Продолжить» line in `task.md` and the linked evidence. If the line is missing or stale after an interruption, inspect recent decisions, relevant cells, snapshots, notes and the working tree. Flag discrepancies and ask only about unresolved choices.
- Briefly state what is done and verified, what awaits the user's decision and the next proposed action. A saved run does not imply its interpretation was accepted. If only the conclusion is pending, resume the discussion using the saved evidence. Keep accepted passages intact and leave note proofreading for final review. If final review was interrupted, resume only the outstanding part. Obtain approval for any uncovered changes.
- On another branch, show its name and ask which lab to resume. Propose the switch before running it. For a new lab, use `$lab-flow N`.
