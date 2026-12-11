---
name: tune
description: >-
  Tune hyperparameters with Optuna following the Google Deep Learning Tuning Playbook — plan a round as one study (scientific and nuisance parameters together, fixed ones listed, quasi-random QMC search in exploration and TPE only in the final exploitation round, the current config as trial 0, a noise-robust objective), get src/tune.py implemented, give the run commands, analyze the study (optuna-dashboard, slice and contour, best per scientific value), re-check the top trials on fresh seeds and apply the result. Use when an experiment needs hyperparameters (usually lr) tuned, when options must be compared fairly, or when the user asks to tune or search hyperparameters.
---

# $tune

Usage: `$tune [lab-N] [tune-<name>] [what to tune or compare]`.

Optuna searches; the Playbook decides what to search. A round is one study and one experiment `tune-<name>` with its card (`$log-experiment plan tune-<name>`, section «Раунд»). Code contract: "Only if the lab uses `$tune`" in `.codex/rules/training-code.md`. Noise and the decision rule: `.codex/rules/experiments.md`. Who starts a study is the user's choice, as for training (section 3).

## 1. Plan the round

- Goal, one sentence. **Exploration**: which parameters matter, where the good region is, whether a scientific value wins once its nuisance parameters are tuned. **Exploitation** (the last round): the best nuisance values for the final config.
- Classify the hyperparameters that matter:
  - **scientific**: what the round compares (depth, ensemble size, augmentation strength); a parameter of the same study, next to the nuisance ones;
  - **nuisance**: tuned jointly, so every scientific value gets its own best. Usually lr, then weight decay; 1–3 parameters;
  - **fixed**: everything else, listed. Conclusions hold only for these values.
- Batch size is not tuned for accuracy: take the largest that fits and runs fast (`--benchmark`), and re-tune lr after changing it.
- Space: log scale for lr and weight decay, about two orders of magnitude around the current value. The current config is trial 0 (`enqueue_trial`): the study shows where it stands.
- Sampler: `qmc` (quasi-random) in exploration: even coverage, so slice and importance plots are not skewed by the sampler. `tpe` only in the exploitation round.
- Objective noise: a trial is one noisy run. If σ (the `base` card) is close to the differences the round must resolve: `--repeats R` (the mean over R seeds) if trials × R fits the budget; otherwise R = 1 with the protocol's smooth proxy as the objective. Either way the top trials are re-checked (section 5).
- Budget: trials × R × time per trial. Time per trial ≈ the `$train` estimate for one run, or less with fewer epochs (`--set epochs=E`; then a fixed parameter of the round). QMC: 16, 32 or 64 trials (powers of two keep the Sobol sequence balanced); TPE: 20–40 for 1–3 parameters. Pick the machine like `$train` does.
- Show the plan (goal, three groups, space, sampler, R, budget, machine, estimated time), wait for approval to record it in the card. The study launch is a separate decision.

## 2. Code

If `fit` or `src/tune.py` is missing, or the space changes, go through `$code-lab` with the contract and the planned `suggest`. Add the dependency with `uv add optuna`. Smoke:

```bash
SMOKE=1 uv run python -m src.tune --study tune-<name> --trials 2 --sampler qmc
```

## 3. Commands

From `lab-N/`, on the chosen machine:

```bash
uv run python -m src.tune --study tune-<name> --trials N --sampler qmc [--repeats R] [--set KEY=VALUE ...]
```

Who starts it: ask as in `$train`, section 3 (Codex runs only on the Mac, in the background).

On the PC, then: `git add runs/tune/tune-<name>.db && git commit -m "run(labN): tune-<name> — study" && git push`. Re-running with the same `--study` resumes it.

## 4. Analyze

- Dashboard for the user: `uv run --with optuna-dashboard optuna-dashboard sqlite:///runs/tune/tune-<name>.db` from `lab-N/`, after approval, with automatic browser opening disabled. Give the printed URL. Use only `@Browser` for an approved preview.
- `study = optuna.load_study(study_name="tune-<name>", storage="sqlite:///runs/tune/tune-<name>.db")`, `df = study.trials_dataframe()`:
  - scientific: the best trials per value (`df.groupby("params_<p>")["value"]`) and `plot_slice` / `plot_contour` against lr: does a value win once lr is tuned for it, or only at one lr?
  - boundary: a parameter whose good values sit at the edge of its range → widen the range and resume;
  - noise: top trials within about 2σ of each other are equivalent; prefer a round value from the good region over the single best trial;
  - importance (`optuna.importance.get_param_importances`): qualitative only; with tens of noisy trials it changes from study to study.
- Decide with the user: show the top 5, the scientific comparison, the boundary and noise checks; then one question in chat, recommendation first: re-check the top trials, widen the range and resume, or another round. The choice feeds the next hypothesis batch (`$lab-flow`, «Hypotheses»).
- In the notebook's tuning section: `optuna.visualization.plot_optimization_history`, `plot_slice`, `plot_contour`, `plot_param_importances` (Plotly; load the renderer from `src.plots` and follow the notebook rules for saved outputs).

## 5. Re-check and apply

- Before any value is fixed: experiment `tune-<name>-check` — the top 3 trials from distinct regions (variant `t<number>`, its params as `--set`) and the current reference (variant `ref`) on fresh seeds (e.g. 45–47), with `--ref tune-<name>-check/ref`. Commands go into the card under «Перепроверка»; run them via `$train`, log via `$log-experiment tune-<name>`.
- A trial that beats `ref` by the decision rule gives the values; all within noise → keep the reference or take a round value from the good region. The values become `Config` defaults or the reference variant's `--set` (via `$code-lab`); they hold only for the round's fixed parameters.
- Report to the user (Russian): round goal, chosen values vs the old ones, the scientific answer, the boundary and noise checks, next step.
