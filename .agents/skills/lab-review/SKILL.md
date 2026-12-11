---
name: lab-review
description: >-
  Review a lab before submission — check the notebook against the stages of task/task.md and the teacher's formatting and submission rules, find missing requirements, data leakage, reproducibility issues, unlabeled plots, conclusions without numbers. Use before submitting, before $pack-submission, or when the user asks whether the lab is ready.
---

# $lab-review

Usage: `$lab-review [lab-N]`.

Review and report only. Interpret a completed historical lab using its assignment, protocol and saved layout. For a `vN` lab, use `reports/iterations/` and compare the summary directly to its runs. Identify gaps against newer project conventions separately.

## 1. Read

- `task/task.md` and `task/assignment.md` (the plan may miss something).
- `lab-N.ipynb` in full, with outputs; `src/*.py`; `reports/results.md`; the cards `reports/experiments/*.md`.

## 2. Check

**Stages**: for each stage of `task.md`, its «Готово, когда» holds: done / partial / missing, with a cell or section reference. Every item of «Оформление и сдача» holds (notebook formatting, required flags, file naming, what to submit). Assignment constraints (forbidden models, required metrics, dataset) are met.

**ML correctness**
- No leakage: scalers, vocabularies, normalization fitted on train only; test is not used for early stopping, tuning or model selection. Test metrics exist only in final runs: every `runs/*/summary.json` with a `test_` key has `"experiment": "final"`.
- `model.eval()` + `no_grad`/`inference_mode` on val and test; `model.train()` restored.
- The metric fits the task (imbalance → macro F1 / balanced accuracy, not accuracy alone).
- Reported numbers come from the best checkpoint, not the last epoch, unless stated otherwise.

**Reproducibility**
- Conventions from `.codex/rules/training-code.md` hold: seeding, seeded splits, `get_device()`.
- The notebook ran top to bottom: monotonic `execution_count`, no error outputs, no cells depending on deleted code.
- No smoke leftovers in outputs (tiny epoch/data counts, `-smoke` run names).
- Final runs have `git_dirty: false` in `summary.json`; dataset versions are pinned in `data.py`.
- Every `load_run(...)` target exists in `runs/` and is committed; notebook numbers match `runs/*/summary.json`; the final configs were chosen on val (their cards), not on test.

**Experiments** (`.codex/rules/experiments.md`)
- Every model with hypotheses has `base` runs on the protocol seeds; «Протокол экспериментов» in `task.md` matches `METRIC`, `MAXIMIZE`, `SEEDS` in `src/config.py`.
- Every ticked hypothesis has a card with a plan, a generated block and «Вывод». Check generated tables in memory using `src.report.experiment_block`, or run `uv run python -m src.report` in an approved temporary copy and compare the reports.
- Verdicts in the text (cards, `task.md`, notebook) match the generated ones: no «лучше» where the block says «в пределах шума».
- A winner picked among > 2 variants, from a study or from screening has its `<exp>-check`.
- `task.md` carries no measured numbers.

**Presentation**: conventions from `.codex/rules/notebooks.md` hold (plot titles and labels, `> **Вывод:**` after key plots, `src` import form). Numbers in conclusions and `reports/` match their sources: use `spawn_agent` with the `numbers-checker` role on every `> **Вывод:**` cell, the hand-written parts of `reports/experiments/*.md` and `reports/eda.md`, with the generated blocks, all `runs/` and the EDA cell outputs as Sources; confirm each mismatch yourself before reporting it. The final conclusions section answers the assignment's questions.

## 3. Report (Russian)

```
## Готовность: <готово / почти / нет>

### Этапы
| Этап | Пункты условия | Статус | Где |
| Оформление и сдача | — | <статус> | <что не выполнено> |

### Проблемы (по важности)
1. [критично] ... — ячейка N — как исправить
2. [важно] ...
3. [косметика] ...
```

Ask what to fix. After fixes, propose `$pack-submission`.
