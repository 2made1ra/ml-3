---
name: log-experiment
description: >-
  Plan a lab experiment in its card before training, generate result tables after a batch and agree on each interpretation with the user. Use for baselines, selected hypotheses, tuning, confirmation and final evaluation.
---

# $log-experiment

Usage: `$log-experiment [plan] <base | h<n> | tune-<name> | final> [lab-N]`.

Rules: `.codex/rules/experiments.md` (protocol, decision rule, logging). The card is a deliverable: Russian.

## 1. Plan: `plan <exp>`, before any run

Sources: the hypothesis line in `task.md` «Гипотезы» (picked by the user, `$lab-flow` «Hypotheses») and the diagnosis behind it, `task.md` «Протокол экспериментов», the `base` card (σ, MDE).

Write `reports/experiments/<exp>.md`:

```markdown
# H<n>: <изменение одной фразой>

Этап K · Модель: <модель> · Категория: <категория> · Референс: `<эксперимент>/<вариант>` · Seeds: <по протоколу / 1 seed — скрининг>

## Гипотеза

- Узкое место: <что показала диагностика и где: файл рана, график, класс на val>
- Изменение → механизм: <что меняем> → <почему это сдвинет val-метрику>
- Ожидаемый эффект: <Δ val-метрики со знаком>; MDE <из карточки base>
- Фиксировано: <остальное>; вспомогательные, перенастроенные под изменение: <lr … или «нет»>

## План

Код: <что меняет `$code-lab`, или «без изменений»>. Команды, по одной на вариант (`$train` запускает их по очереди):

    uv run --locked python -m src.train --exp h<n> --variant <вариант> --ref <эксперимент>/<вариант> --set <поле>=<значение>

## Результаты

<!-- report:h<n> -->
<!-- /report -->

## Вывод

<после ранов>
```

Use a single literal command per line in a code block under `## План`. Give each training command an explicit `--exp` and `--variant`, repeat `--set` for multiple overrides. The default seeds come from `src/config.py`. Specify `--seeds` for screening or independent confirmation. Keep shell chains, benchmarks, smoke and monitoring outside the plan. The card is the source for `$train plan` and `$train check`.

By experiment:

- `base`: «Гипотеза» → «Протокол»: the reference config of each model (variant = model), what the seed controls (init only, or the split too), the repeats chosen and why.
- `tune-<name>`: «Гипотеза» → «Раунд»: the `$tune` plan (`$tune`, section 1), the command is `src.tune`. Its re-check goes into the same card as block `<!-- report:tune-<name>-check -->`.
- `final`: «Гипотеза» → «Финальные конфигурации»: the accepted variant of each model and the card that chose it. The baseline model is the reference of the others (`--ref final/<модель>`): the table then shows Δ on test.
- A `<exp>-check` gets its own block and commands under `## Перепроверка` in the parent card. Specify the same fresh seeds for both variants.

## 2. Results: `<exp>`, after the runs

1. For training runs, require the snapshot verification from `$train check` for the relevant variants. Reuse it if still current. For an Optuna study use `$tune` and its study database. For PC results first obtain approval for the transfer.
2. Once per completed batch, with approval, run `uv run --locked python -m src.report` from `lab-N/` to fill the generated blocks and `reports/results.md`.
3. Read the block and, where the interpretation needs them, the runs' `history.csv` (curves) and val `predictions.csv` (errors). Code diff: `git diff <reference commit> <variant commit> -- src/` (commits are in the block); a `-dirty` commit means uncommitted code: say so in «Вывод».
4. Complications: `rg -n "# усложнение:" src/` and the «Усложнения» of `$code-lab` reports. A complication in the diff without such a comment → «причина не зафиксирована», and tell the user.
5. Draft «Вывод» in chat with `$write-conclusion`. Quote only the key numbers supported by the block. Use the agreed evaluation protocol. When uncertainty cannot be estimated, explain the limitation and report the observed result.

   ```markdown
   - Вердикт: <подтвердилась / не подтвердилась / в пределах шума> — <вариант, Δ ± SE и вердикт из блока>
   - Интерпретация: <почему, по кривым и ошибкам; что это говорит о механизме>
   - Решение: <новый референс / сначала `<exp>-check` (выбран из > 2 вариантов, из study или скрининга) / отклонена>
   - Усложнения: <что — зачем, или «нет»>
   - Дальше: <следующий шаг>
   ```

   - `base`: «Вердикт» → «Шум»: σ and MDE of each model from the block; «Решение»: the protocol holds, or what changes (more repeats, a re-drawn split, a proxy metric), written to `task.md` «Протокол экспериментов».
   - `final`: «Вердикт» → which models differ beyond noise on test; no decisions follow from it.
6. Agree on this point's interpretation, decision and corresponding notebook text together. Save only approved text at the named targets. Include the card and notebook in the same `numbers-checker` pass via `$write-conclusion`. If the notebook evidence is missing, arrange it via `$code-lab` first.
7. After acceptance and verification, with approval tick `- [x] H<n> …: <вердикт>` (words only) in `task.md` and link the card and cell IDs in «Результаты».

## 3. Finish

Summarize the decision and next step in 2–3 lines. Propose the experiment commit and wait for user approval.
