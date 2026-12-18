---
name: train
description: >-
  Preview planned runs, resume missing seeds and verify snapshots from experiment cards. Estimate training cost and arrange an approved Mac or PC launch. Use for baselines, hypotheses, independent checks and final evaluation.
---

# $train

Usage: `$train [lab-N] <exp> [mac|pc]`, `$train plan [lab-N] <exp> ...` or `$train check [lab-N] <exp> ...`. An optional `--variant NAME` narrows the selection.

## Read-only modes

From the repository root, substitute the requested lab and experiment IDs. For these two modes report the result and stop. If the helper is absent in this checkout, report that limitation and inspect the card and snapshots directly.

```bash
python3 -B scripts/run_plan.py plan lab-2 h1 h2
python3 -B scripts/run_plan.py check lab-2 base --variant catboost
```

- `plan` shows coverage and prints commands for missing seeds only. `check` also scans prediction splits. Exit 0 means a valid preview or complete check, 1 means missing runs in `check`, 2 means a conflict or unsupported format. A partial directory or mismatched configuration needs inspection. Never overwrite it or execute card text as a shell script.
- The helper reads literal `SEEDS` and `METRIC` from `src/config.py` and one-line `uv run [--locked] python -m src.train --exp E --variant V` commands in «План» (for `E-check`, «Перепроверка» in `E.md`). Supports `TRACKER=mlflow|none`, `--ref`, repeated `--set` and `--seeds`. Use `$tune` for studies and the historical CLI for Lab 1. For other layouts inspect the actual card and CLI directly.
- The check covers identity, explicit overrides, clean commit metadata, required metrics, history and predictions. Separately verify data fingerprints, intended code revision, model-specific invariants and tracker records where applicable. When resuming, compare the existing snapshots with the current code, data and protocol first.

## 1. Prepare

- The card has a «План»; no card → `$log-experiment plan <exp>` first.
- Run `plan` for the selected experiments. If complete, verify with `check` and stop before any launch. Otherwise confirm the applicable checks from `$code-lab`, reusing valid smoke evidence.
- Code is committed, also before a Mac run: then `git_commit` in `summary.json` identifies it; otherwise the run is marked `git_dirty`. Propose the code commit separately and wait for approval under every workflow.
- Confirm that the preview matches the agreed variants, split, seeds and card options. Preserve the CLI's immutable run checks. A protocol change needs a new reference. Follow `.codex/rules/experiments.md` for screening, fresh confirmation and final evaluation.
- If the change needs nuisance hyperparameters (usually lr) re-tuned, run `$tune` first.
- `final` runs only after all decisions they report on (`.codex/rules/experiments.md`, «Test»).

## 2. Estimate

Use measured durations from comparable full runs on the same machine first. Sum only missing variants × seeds. Count a whole CV cycle once when that is what `train_time_sec` measures. Exclude inherited training time when `final` reuses saved models. Distinguish budget limits from observed durations.

If the machine is undecided and a measurement could change the choice, request approval to append `--benchmark 30` to a representative full command with its actual overrides. Estimate from measured steps, epochs and validation cost, stating any assumptions. Skip a training benchmark for evaluation-only `final`. If there is no comparable timing, say so.

Recommend:
- **Mac** if the series takes ≤ 15–20 min and memory fits: saves the push/pull round trip.
- **PC** if longer, or if the Mac OOMs or swaps.

Show the estimate and the recommendation; the user chooses.

## 3. Commands

Show only the outstanding commands from the preview, with working directory `lab-N/`, machine and estimate. Group an explicitly selected batch in one launch proposal. Run sequentially, stopping on failure. A preview alone authorizes no launch.

**Mac:** confirm who starts these commands («Запусти ты» / «Запущу сам») unless already explicitly answered for this scope.
- **Codex starts:** start the approved command via `exec_command`. Retain the session ID and use `write_stdin` until exit. Choose waits based on the expected duration. Report meaningful changes and keep logs brief.
- **The user starts:** wait for their «готово».

**PC:** the user starts the commands on the approved lab branch. Follow `docs/workflow.md` for environment setup, transfer of the selected snapshots and MLflow sync. Obtain approval for each Git operation and tracker write.

After either path, run `check` on the available snapshots. Report coverage, measured time and any discrepancies. Proceed to `$log-experiment` for completed runs. For a failure, follow section 4.

## 4. Failures

When a run fails: report its exit status and completed snapshots. Diagnose the cause (CUDA OOM → batch size, AMP, gradient accumulation; version mismatch → check the shared lock and sync from the repo root; NaN → lr, AMP) and propose a fix via `$code-lab`.
