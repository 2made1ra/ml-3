---
name: new-lab
description: >-
  Start a new Deep Learning lab from its assignment (screenshot, PDF or md) — run the $plan-lab analysis (transcript, interview, stage plan task/task.md), then create lab-N/ from the template as a member of the repo's uv workspace and a notebook skeleton following the assignment's sections. Writes no solution code (that is $code-lab). Use when the user starts a new lab or brings a new assignment.
---

# $new-lab

Usage: `$new-lab <lab number> [assignment file or attached image]`.

Assignment analysis, scaffold and environment. Data, models and training come later via `$code-lab`.

## 0. Branch

The lab lives on branch `lab-N` ("Git" in `AGENTS.md`). If it exists, propose switching to it. Otherwise, show the following commands and get approval for the branch operations:

```bash
git switch main && git pull && git switch -c lab-N
```

Uncommitted changes on `main`: ask the user first (commit them to `main`, or carry them into the branch). Assignment files already dropped into `lab-N/task/` are untracked and move with the switch.

## 1. Plan

- If `lab-N/` exists, inspect it (the assignment may already be there) and overwrite nothing.
- Follow `.agents/skills/plan-lab/SKILL.md`: transcript `task/assignment.md`, interview, stage plan `task/task.md`. Continue only when the assignment was readable.

## 2. Scaffold

Target layout: see "Layout" in `AGENTS.md`.

- `cp -R .agents/skills/new-lab/templates/src lab-N/src`; copy `templates/pyproject.toml` with `lab-N` replaced; in `src/config.py` set `project = "dl-lab-N"` and `METRIC`, `MAXIMIZE`, `SEEDS` from «Протокол экспериментов» of `task.md`.
- Create empty `runs/`, `reports/experiments/`, `submission/`.
- After approval, run `uv lock` and `uv sync --all-packages --locked` from the repo root: `lab-N` joins the workspace (`members = ["lab-*"]` in the root `pyproject.toml`), and its resolved dependencies enter the shared lock. Review the lock diff and flag any change to existing packages, particularly torch. Lab-specific packages: `uv add <pkg>` from `lab-N/`. If a package needs a version that conflicts with an earlier lab, declare the conflict in the root `pyproject.toml` ("Environment" in `AGENTS.md`).
- Run the static checks from "Checks" in `AGENTS.md` (no smoke yet: there is no `train.py`). The template must pass.

## 3. Notebook skeleton lab-N.ipynb

- First cell: `get_ipython().run_line_magic("load_ext", "autoreload")  # dev-only` and `get_ipython().run_line_magic("autoreload", "2")  # dev-only` (a `%` magic treats a trailing comment as its argument and fails).
- Lab title, then one section per assignment section with its original numbering (`## 1.2 ...`): a markdown cell with the requirement, an empty code cell, a placeholder for `> **Вывод:**`.
- Teacher-required cells from «Оформление и сдача» (e.g. a flag cell) where the assignment puts them.
- A final section «Итоговые выводы». Configure Plotly output for this notebook through `src.plots` before showing the first figure (see `.codex/rules/notebooks.md`).

## 4. Finish

- Show the user the stage list, the decisions and the open questions from `task.md`. Never resolve ambiguities silently.
- Offer to commit the scaffold and push the branch: `git push -u origin lab-N`. The PC can then pull the branch, including its Backlog.md tasks.
- Next step: `$code-lab all` (stage by stage) or `$code-lab stage 1`.
