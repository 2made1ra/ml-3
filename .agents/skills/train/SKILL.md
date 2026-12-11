---
name: train
description: >-
  Run one experiment's training — the variant commands of its card reports/experiments/<exp>.md on the protocol seeds — estimate the time of the whole series via --benchmark, recommend a machine (Mac M4 or PC with RTX 4090), give exact commands and ask who starts them (the user, or Codex on the Mac in the background). Use when code is ready to train, for base / h<n> / <exp>-check / final runs, or when the user asks where to train or how long it takes.
---

# $train

Usage: `$train [lab-N] <exp> [mac|pc]`.

Runs one experiment: every command in the «План» of `reports/experiments/<exp>.md`, each on its seeds. The commands are the same on either machine; the user chooses who starts them (section 3). Output: `runs/<exp>-<variant>-s<seed>/` (committed) and child runs under the experiment's parent run in that machine's MLflow. Rules: `.codex/rules/experiments.md`.

## 1. Prepare

- The card has a «План»; no card → `$log-experiment plan <exp>` first.
- Smoke must pass (see "Checks" in `AGENTS.md`).
- Code is committed, also before a Mac run: then `git_commit` in `summary.json` identifies it; otherwise the run is marked `git_dirty`. Propose the code commit separately and wait for approval under every workflow.
- Run names are never reused: `parse_cli` checks every `<exp>-<variant>-s<seed>` before the first run starts. After a crash, rerun only the missing seeds (`--seeds 44 45`).
- If the change needs nuisance hyperparameters (usually lr) re-tuned, run `$tune` first.
- `final` runs only after all decisions they report on (`.codex/rules/experiments.md`, «Test»).

## 2. Estimate

Skip if the user already chose the machine: in chat or in «Решения» of `task/task.md`.

```bash
uv run python -m src.train --exp <exp> --variant <variant> --benchmark 30
```

One run ≈ `sec/step × steps/epoch × epochs` + 15–25% for validation; the series ≈ one run × variants × seeds. The 4090 is 5–15× faster than M4/MPS; less for small models bound by the dataloader. The Mac has 16 GB unified memory: a large batch or model may not fit or may swap.

Recommend:
- **Mac** if the series takes ≤ 15–20 min and memory fits: saves the push/pull round trip.
- **PC** if longer, or if the Mac OOMs or swaps.

Show the estimate and the recommendation; the user chooses.

## 3. Commands

From `lab-N/`: the card's commands joined with `&&`, e.g.

```bash
uv run python -m src.train --exp h3 --variant 256x3 --ref base/tabm --set d_block=256 && \
uv run python -m src.train --exp h3 --variant 128x3 --ref base/tabm --set d_block=128
```

**Mac:** show the commands, then ask who starts them with one question in chat, giving the time estimate: «Запусти ты» / «Запущу сам». Never start a full run without that answer.
- **Codex starts:** start the approved command in `lab-N/` with `exec_command` and a short initial yield. If it returns a session ID, retain it and check with `write_stdin` until an exit code is returned. Verify every planned `runs/<exp>-*/summary.json`, report duration and propose `$log-experiment <exp>`. For a failure, follow section 4.
- **The user starts:** wait for their «готово», then `$log-experiment <exp>`.

**PC** (always started by the user: Codex has no access to it; works on the lab branch `lab-N`): first commit and push the code on the Mac (only with the user's consent: `feat(labN): ...`). Then on the PC:

```bash
git fetch && git switch lab-N && git pull && uv sync --all-packages --locked && cd lab-N
<the card's commands>
git add runs && git commit -m "run(labN): <exp> — раны" && git push
```

Live curves during training: `mlflow ui` on the PC. Then on the Mac: `git pull` → `uv run python -m src.sync_mlflow` → `$log-experiment <exp>`.

The PC commits only `runs/`, so editing the notebook and `src/` on the Mac meanwhile causes no conflicts.

## 4. Failures

When a run fails: report its exit status and completed snapshots. Diagnose the cause (CUDA OOM → batch size, AMP, gradient accumulation; version mismatch → check the shared lock and sync from the repo root; NaN → lr, AMP) and propose a fix via `$code-lab`.
