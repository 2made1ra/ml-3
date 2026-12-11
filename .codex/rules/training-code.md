# Training code in src/

## Priorities

1. The requirement is met correctly (the assignment and the spec's "Done when").
2. Among working solutions, the simplest one wins.

Simplicity never justifies dropping something the goal needs. Complexity is allowed only when the goal needs it, and then it must be justified.

## Complications

A complication is anything beyond the straightforward implementation: an item from the forbidden list below, or an extra technique (AMP, gradient accumulation, custom loss, custom scheduler, mixed or custom sampling, caching, multiprocessing tricks, a hand-written replacement for a library primitive).

- Each complication has a reason tied to the goal: a requirement, a measured problem (OOM, NaN, too slow, metric not reached), or a constraint of the assignment. "Might help" or "best practice" is not a reason.
- Each complication carries a one-line Russian comment with its reason where it is introduced: `# усложнение: <зачем> (<чем подтверждено>)`, e.g. `# усложнение: accumulation 4 шага — batch 128 не влезает в 24 GB (OOM на v2)`.
- Each complication is reported to the user with its reason (see `$code-lab`), and logged in the experiment card (see `$log-experiment`).

## Simplicity

Lab code is read by a student and a teacher. Applies to `src/` and notebook code cells.

- Implement exactly what the spec or requirement asks. No extra features, options, CLI flags, `Config` fields or "nice to have" metrics.
- A `Config` field only for a value that actually changes between experiments. Everything else is a plain constant or argument.
- Functions over classes. A class only where the framework requires one (`nn.Module`, `Dataset`, `LightningModule`) or it holds real state (`Tracker`).
- Forbidden unless the spec names them as a justified complication: inheritance hierarchies beyond the framework base class, abstract base classes, registries, factories, builder or strategy patterns, custom decorators, metaclasses, `Protocol`/generic typing, plugin or hook systems.
- No generalization for hypothetical cases: no parameters, branches or modules for "future" models, datasets or devices.
- Use library primitives instead of hand-written equivalents: `nn.Sequential`, torchvision/`timm` models, `torchvision.transforms.v2`, `sklearn.metrics`, `torch.optim.lr_scheduler`.
- Flat and explicit: a train/eval loop written out step by step. Guidelines, not limits: nesting depth about 3, a function about one screen (~40 lines). Split only by meaning (`train_one_epoch`, `evaluate`), never just to hit a number.
- No defensive code for impossible states. `try/except` only for a specific expected error, never bare or broad.
- Type hints on public function signatures with plain types (`int`, `Tensor`, `pd.DataFrame`, `X | None`).
- Files: the template modules + `data.py`, `models.py`, `train.py`. A new module only if the spec names it.
- If you see a simpler solution than the spec, do not deviate silently: implement the spec and propose the simpler variant in the report.
- If the simple solution cannot meet the goal, do not cut the goal: add the minimal complication that fixes it and report it with the reason.

## Docstrings and comments

- Every public function and class gets a docstring; private helpers (`_name`) only if non-obvious.
- One line, Russian, says what it does or returns, not how: `"""Возвращает train/val/test DataLoader'ы."""`.
- A second line only for something the signature does not show (shape, units, side effect): `"""Логиты формы (batch, num_classes)."""`.
- No `Args:`/`Returns:`/`Raises:` sections, no restating of type hints, no examples.
- Comments only for a non-obvious "why", one line. No comments that restate the code.

## Conventions

- Device: `get_device()` from `src/utils.py` only (cuda → mps → cpu). No `.cuda()` or `device="cuda"`. AMP: `torch.autocast(device_type=device.type, ...)`; bf16 on CUDA, fp16 on MPS only if verified.
  - Libraries that pick a device themselves get it from `get_device()` explicitly; never rely on their auto-detection, some skip MPS. Lightning / `pytorch_tabular`: `accelerator` = `"gpu"` for cuda, `"mps"`, `"cpu"`. sklearn-style wrappers: `device=get_device()`.
  - CPU on a Mac or the PC only for a model that fails or gives wrong results on MPS/CUDA (unsupported op, NaN). Then that model alone runs on CPU, with a `# усложнение:` comment naming the error. Gradient boosting (CatBoost, LightGBM, XGBoost) runs on CPU on the Mac: they have no MPS support.
- Datasets are defined in `src/data.py`: on macOS, `DataLoader(num_workers>0)` cannot pickle classes defined in a notebook. `pin_memory=True` on CUDA only.
- All hyperparameters live in `Config` (`src/config.py`), including the run's identity: `experiment`, `variant`, `reference`, `seed` (`run_name` is derived from them). Protocol constants: `METRIC`, `MAXIMIZE`, `SEEDS` (`.codex/rules/experiments.md`). `smoke_if_needed()` shrinks epochs, batch and data under `SMOKE=1` and sets `smoke=True` (name suffix `-smoke`) and `tracker="none"`.
- Logging goes through `src/tracking.py` only; no direct `mlflow.*` calls elsewhere. Every run is a child of its experiment's parent run, tagged `experiment` / `variant` / `seed`. The full `asdict(cfg)` is logged; summary metrics go through `tracker.summary()` (prefix `summary/`).
- Pin the dataset version in `src/data.py` as a module constant: kagglehub handle `owner/name/versions/N`, HF `load_dataset(..., revision="<commit sha>")`. The run's `git_commit` then identifies the data too.
- Seeding: `seed_everything(cfg.seed)` at run start; a seeded `generator` for `random_split` and `DataLoader`. The train/val split follows `task.md` «Протокол экспериментов»: fixed (a constant seed), or re-drawn from `cfg.seed` with the same logic (stratified, grouped, temporal); test is always the same.
- `train(cfg)` first calls `check_new_run(cfg.run_name)` from `src/results.py`: runs are immutable.
- At the end of training: `tracker.log_inputs({"train": ..., "val": ..., "test": ...}, source=DATASET)`; `run_dir = save_run(cfg, history, metrics, predictions, device=..., tracker_run=tracker.run_ref, data=fingerprint(train, val, test))` (`fingerprint` in `src/data.py`: dataset id, sha256 of the file, sha256 of each split's row indices); `tracker.log_artifacts(run_dir)`; key plots via `tracker.log_figure(fig, "<name>.html")`; `tracker.finish()`. Metrics: `val_<metric>` of the best checkpoint and `train_time_sec`; final runs add `test_<metric>` and `inference_time_sec` (test predict). `predictions.csv` holds val predictions (error analysis drives hypotheses), plus test rows in final runs. Column and key conventions are in the docstring of `src/results.py`. Anything the notebook needs from model weights (Grad-CAM, error examples) is computed at the end of training on val (on test only in final runs) and saved as a small file in `runs/<run_name>/`.
- `src/train.py` contract:
  - `train(cfg) -> dict`: train, early stopping on val, best checkpoint to `artifacts/<run_name>_best.pt`, val metrics and predictions of the best checkpoint; test only if `cfg.is_final` (`save_run` refuses it otherwise); `save_run(...)`.
  - CLI `uv run python -m src.train --exp E [--variant V] [--ref E/V] [--seeds S ...] [--set KEY=VALUE ...] [--benchmark K]`: `configs, steps = parse_cli()` from `src/config.py` gives one config per seed (default `SEEDS`, one seed under `SMOKE=1`) and checks every run name first; then `benchmark(configs[0], steps)` if `steps`, else `train(cfg)` for each. A variant is a set of `--set` overrides; a lab-specific choice (e.g. the model family) is a `Config` field, not a new flag.
  - `--benchmark K`: K steps on the full config, no tracker, no saving; print `sec/step`, `steps/epoch`, estimated total time.
  - Only if retraining for final runs is too expensive (> 30 min per run): a `Config` field `source = "<exp>/<variant>"`; with it, `train(cfg)` loads `artifacts/<exp>-<variant>-s<seed>_best.pt` and evaluates it on val and test instead of training. The checkpoints must be on that machine.
- Only if the lab uses `$tune`:
  - `src/train.py` also exposes `fit(cfg, tracker) -> tuple[nn.Module, list[dict], dict]`: training with early stopping on val; returns the best model, the history and the best val metrics. No test, no checkpoint, no `save_run`. `train(cfg)` = tracker + `fit` + test of the best model if final + checkpoint + `save_run`.
  - `src/tune.py`:
    - `suggest(trial) -> dict`: the round's search space as `Config` overrides, scientific and nuisance parameters together.
    - `objective(trial, base, repeats)`: `params = suggest(trial)`; for each seed in `SEEDS[:repeats]`: `cfg = replace(base, **params, variant=f"t{trial.number}", seed=seed)`, `tracker = init_tracker(cfg)` (a child of the study's parent run), `fit(cfg, tracker)`, `tracker.summary(metrics)`, `tracker.finish()`. Returns the mean of the objective metric (`val_<METRIC>` or the protocol's proxy); the per-seed values go to `trial.set_user_attr("values", [...])`.
    - CLI `uv run python -m src.tune --study tune-<name> --trials N --sampler qmc|tpe [--repeats R] [--set KEY=VALUE ...]`. Base: `Config(experiment=args.study).override(args.set).smoke_if_needed()`. Study: `optuna.create_study(study_name=args.study, storage=f"sqlite:///runs/tune/{args.study}{'-smoke' if base.smoke else ''}.db", load_if_exists=True, direction=<of the objective metric>, sampler=...)`: `optuna.samplers.QMCSampler(scramble=True, seed=base.seed)` for `qmc`, `optuna.samplers.TPESampler(seed=base.seed)` for `tpe`. A new study first gets `study.enqueue_trial(<base values of the searched parameters>, skip_if_exists=True)`: the current config is trial 0. At the end print the best value and params and the top 5 trials.
  - Test data is never used in tuning.
- Importing a module must not run anything. CLI code goes under `if __name__ == "__main__":` (packing removes it).
- Import sibling modules as `from src.utils import ...`, not relative imports.
- Lightning only if the lab chose it.
- `# user-owned` marks code the user wrote: on its own line directly above a `def`/`class`, it protects that definition; as the first line of a file, the whole file. Agents may read and call it, never edit, move or reformat it without the user's explicit request. Lint and format findings in user-owned code are reported, not fixed.
- No tests. Quality gates: `ruff` and `ty` (config in the root `pyproject.toml`). `# noqa` / `# ty: ignore[...]` only for confirmed false positives, with a short reason.
