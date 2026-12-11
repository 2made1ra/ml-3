---
name: continue-lab
description: >-
  Resume the lab of the current lab-N branch in a fresh Codex chat. Use when the user says «продолжаем лабу», «дальше по лабе» or requests $continue-lab.
---

# $continue-lab

Read the current branch with `git branch --show-current`.

- On `lab-N`, follow `.agents/skills/lab-flow/SKILL.md` for lab N. Read the state helper output and recent recorded decisions, then tell the user what the next action will change and obtain approval.
- On another branch, show its name and ask which lab to resume. Propose the switch before running it. For a new lab, use `$lab-flow N`.
