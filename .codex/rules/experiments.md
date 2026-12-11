# Experiments

An experiment answers one question: does a change move the main val metric by more than the run-to-run noise? It is the unit of planning, running and logging. Code contract: `.codex/rules/training-code.md`. The flow: `docs/workflow.md`.

## Protocol

Fixed in `task.md` «Протокол экспериментов» before the first hypothesis: drafted by `$plan-lab`, refined after EDA from `reports/eda.md` (`experiment-planner`, mode `protocol`), finalized after `base`. In code: `METRIC`, `MAXIMIZE`, `SEEDS` in `src/config.py`.

- **Main metric**: the val metric that decides, and its direction. A smoother proxy (val loss, NLL, perplexity) may drive screening and `$tune` when the main metric is noisy (small val; accuracy or F1 on rare classes), only if it ranks the `base` runs and the first variants like the main metric. Decisions use the main metric.
- **Split**: test is fixed and held out. Train/val is fixed (large or official val), or re-drawn from the seed when val is small. A re-draw keeps the split logic: stratified, grouped by subject or session, rolling origin for time series.
- **Repeats** (`SEEDS`), by the cost of one run (`--benchmark`):

  | One run | Repeats | Variants |
  | --- | --- | --- |
  | ≤ 2 min | 5; small val → split re-drawn per seed | all on 5 seeds |
  | 2–30 min | 3 | all on 3 seeds |
  | > 30 min | 2–3, reference only | screening on 1 seed or a reduced setting (fewer epochs, a data fraction); the best confirmed on the protocol seeds |

  A reduced setting screens only changes whose effect should not depend on it: not regularization, training length or data size.
- **Stochastic evaluation** (sampling, generation, RL episodes, decoding with temperature) has a fixed size (samples, episodes) and uses the run's seed.
- A protocol change (split, metric, val size) is not compared by Δ: it starts a new reference (`base` again).

## Noise floor

- Experiment `base`: the reference config of each model on `SEEDS`, before the first hypothesis on that model. Its std σ is the noise floor. The card states σ and MDE ≈ 2·σ·√(2/n): the smallest Δ that n repeats can see.
- `base` again after a protocol change or for a new model.

## Decision rule

`src/report.py` applies it. Never judge by eye or by one seed.

- Δ = variant − reference on `val_<METRIC>`. On ≥ 2 common seeds the comparison is paired: SE = std of the per-seed differences / √n, so the shared split and init noise cancels. Otherwise SE = √(s_v²/n_v + s_r²/n_r), with s_v = s_r for a single-run variant.
- |Δ| > 2·SE in the good direction → «лучше», in the bad one → «хуже», else «в пределах шума». A null result is a result: it goes into the conclusions and is not re-run until it wins.
- Winner's curse: a variant picked among > 2 variants, from a `$tune` study or from 1-seed screening is confirmed before it becomes the reference. Experiment `<exp>-check` re-runs it and the reference on fresh seeds (e.g. 45–47); only the check counts.
- All variants of all experiments use the same `SEEDS`, so comparisons stay paired.

## Hypotheses

- They come from a diagnosis of the current reference, never from test: test is not computed before the final runs. They are phrased in val terms.
- Diagnosis: σ and MDE; learning curves in `history.csv` (train/val gap, convergence, spikes); errors by class or slice on val (`predictions.csv`); a data-size curve (`data_fraction` 0.25 / 0.5 / 1) when more data is a candidate; the cost of a run.
- Bottleneck → categories to try first:

  | Symptom | Bottleneck | First categories |
  | --- | --- | --- |
  | train and val both poor, train loss high or still falling | underfitting | capacity/architecture; training (lr, schedule, longer) |
  | train ≫ val, val loss rising | overfitting | data (augmentation, more data); training (regularization, early stopping); capacity (smaller, pretrained) |
  | some classes or slices fail | data or objective mismatch | data (balancing, targeted augmentation); training (loss weighting); decision rule (thresholds, calibration) |
  | large σ, loss spikes, divergence | unstable optimization | training (lr, warmup, clipping, batch size) |
  | val flat over the data fraction | inductive bias | capacity/architecture (pretrained backbone, another family) |
  | expected effects below MDE | measurement | evaluation protocol (more repeats, larger val, proxy metric) |

- Categories, with their `task.md` labels: data «данные»; training «обучение» (loss, regularization, optimization); capacity/architecture «ёмкость/архитектура»; decision rule/inference «решающее правило/инференс» (thresholds, calibration, TTA, decoding, ensembling); evaluation protocol «протокол оценки».
- A hypothesis states the bottleneck with its source, the change, the mechanism, the expected Δ against MDE, the variants and the cost. Expected Δ below MDE → more repeats, or the option is not offered.
- One experiment = one scientific change with ≤ 4 variants besides the reference (Google Tuning Playbook). Nuisance hyperparameters re-tuned for the change (usually lr) are named; everything else stays fixed. More values, or ≥ 2 interacting parameters → a `$tune` study with the scientific parameter inside.
- The user picks hypotheses (`$lab-flow`, «Hypotheses»); only listed ones run. Protocol experiments (`base`, `<exp>-check`, `final`) need no pick.
- An assignment quota («≥ N гипотез») is met by diagnosis-backed hypotheses with expected Δ ≥ MDE; a verdict «в пределах шума» counts. Never pad it with knob sweeps.

## Test

- Only in final runs (`--exp final`): after all decisions, on `SEEDS`. `save_run` refuses test metrics anywhere else. Nothing is decided after seeing test.
- Non-final runs, cards, `results.md`, hypotheses and verdicts: val only.
- An assignment that wants test for an intermediate model: freeze that config and run it as `final`.

## Logging

- Run name `<exp>-<variant>-s<seed>` (`Config.run_name`). Experiment ids: `base`, `h<n>` (numbered per lab), `tune-<name>`, `<exp>-check`, `final`. Names are never reused: a rerun after a bug gets a new variant or id.
- One card per experiment, `reports/experiments/<exp>.md` (template: `$log-experiment`); a `-check` goes into its experiment's card. The plan is written before the runs, the verdict after.
- Numbers: `uv run python -m src.report` generates them into the cards' `<!-- report:<exp> -->` blocks and `reports/results.md`; the notebook computes its tables with `src.report`. Never typed into a table.
- By hand: verdict, interpretation and decision, with at most 2–4 numbers quoted from a generated block (checked by `numbers-checker`). `task.md`, commit messages and the board carry verdicts in words and links, no measured numbers.
- Failures, rejected ideas and complications (with reasons) go into the card: they are raw material for the conclusions.
- Cards are deliverables: Russian.
