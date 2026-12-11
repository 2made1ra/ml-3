---
name: plan-lab
description: >-
  Analyze a lab assignment (screenshot, PDF or md) — transcribe it to task/assignment.md, interview the user on open choices, and write task/task.md, the stage plan that the agent, the other skills and the user work from. Use when an assignment arrives (called by $new-lab), when it changes or a new part is released, or when the user asks to re-plan a lab.
---

# $plan-lab

Usage: `$plan-lab <lab number> [assignment file or attached image]`.

Output, both in Russian: `task/assignment.md` (the assignment as text) and `task/task.md` (the plan). `task.md` is the lab's single source of truth for what must be done; every other skill works from it.

## 1. Intake

- Read Markdown and text directly. For PDF, extract text locally by page and check any unreadable pages visually. Inspect supplied images with the available image viewer.
- Never guess unreadable text. A full-page screenshot is often downscaled in transfer (e.g. 197×2000 px: only headings readable). Then tell the user what is readable and ask for a PDF (browser: Print → Save as PDF), the copied text, or one screenshot per screen.
- Propose the files to copy into `lab-N/task/`. If the source is inaccessible, ask the user to attach it or place it in `lab-N/task/`.
- Transcribe the assignment into `task/assignment.md`: full text with the original numbering, headings, points, links and code snippets; no paraphrasing. Mark unreadable spots `[неразборчиво]`.
- Re-plan (`task.md` exists): keep checked stages, «Решения», «Результаты» and «Доска» links; report what changed in the assignment.

## 2. Analyze

From `assignment.md` extract:

- parts and points: per section and totals;
- per section: what must be done and what must appear in the notebook;
- the teacher's conventions: required flags or variables (e.g. `FAST_MODE`), notebook formatting, file naming, what to submit, deadlines;
- constraints: allowed and forbidden models, libraries, metrics, datasets;
- choices left to the student: dataset, architectures, optional parts;
- the protocol inputs (`.codex/rules/experiments.md`, «Protocol»): the main metric, the val size (per class or slice for rare ones), the split structure (groups, time order, an official split), the expected cost of one run.

Map each convention onto our flow and note conflicts. Example: a quick-run flag vs `SMOKE`; "training runs inside the notebook" vs the notebook reading `runs/`.

## 3. Interview

Ask a short group of questions in chat, recommendation first. Ask only what the assignment does not settle:

- choices left to the student, 2–3 options each with a recommendation (e.g. a dataset: size that fits the Mac/4090 budget, clean target, explicit license);
- the target: which parts and points to aim for;
- conflicts between the teacher's conventions and our flow, with a proposed mapping;
- ambiguities in the text.

Answers go to «Решения». Unresolved items stay in «Неясности».

## 4. Write task/task.md

```markdown
# Лабораторная N: <тема>

Условие: `task/assignment.md` (оригиналы: `task/<файлы>`) · Разобрано: YYYY-MM-DD · Дедлайн: <если есть> · Доска: <эпик, пишет $backlog-sync>

## Цель
<1–3 предложения>

## Баллы
| Часть | Максимум | Делаем |
| --- | ---: | --- |
| I. <название> | <N> | да / нет |

## Решения
- <вопрос> → <решение> (пользователь / по условию)

## Оформление и сдача
- <требования преподавателя: оформление ноутбука, обязательные флаги, имя файла, что сдавать>
- В нашем флоу: <как выполняем каждое требование>

## Ограничения
- <что запрещено или обязательно>

## Протокол экспериментов
- Метрика: <основная val-метрика, больше/меньше — лучше> (`METRIC`, `MAXIMIZE` в `src/config.py`); прокси для скрининга и `$tune`: <val loss / нет>
- Разбиение: test — <как, размер>, только в финальных ранах; train/val — <фиксированное / перевыбирается по seed>, <stratified / по группам / по времени>
- Повторы: <n> seeds (`SEEDS`), один ран ≈ <оценка>; варианты: <все на n seeds / скрининг на 1 seed, лучшие — перепроверка>
- Шум и MDE: `reports/experiments/base.md`

## Этапы

### [ ] Этап 1. <название> — п. <номера условия>, <баллы>
- Требование: <кратко, близко к условию>
- В ноутбуке: <секция, таблицы, графики, выводы>
- Как: <скиллы: `$code-lab`, `$tune`, `$train`, `$write-conclusion`>
- Готово, когда: <проверяемый критерий>
- Результаты: <карточки reports/experiments/<эксп>.md и вердикты словами, без чисел — заполняется по ходу>
- Доска: <задача, пишет $backlog-sync>

## Неясности
- <открытые вопросы>
```

- One stage = one coherent piece of work that ends in something checkable in the notebook: usually one assignment section, sometimes two small ones. Stages are listed in the order of work.
- «Как» names the skills and subagents: the data stage starts with `eda-analyst` (EDA, `reports/eda.md`) and ends with `experiment-planner` (mode `protocol`); `$code-lab` for any code, `$tune` when hyperparameters are tuned or options compared, `$train` when the stage trains, `$write-conclusion` when the section asks for conclusions.
- «Готово, когда» is checkable: a notebook element, a number in `runs/`, a passed check. Not "сделано хорошо". In an experiment stage it counts `base`, the experiments with verdicts (a quota «≥ N гипотез» only with diagnosis-backed ones) and the final runs; a target metric only if the assignment sets one.
- «Протокол экспериментов» follows `.codex/rules/experiments.md`, «Protocol»: drafted from the protocol inputs (section 2), finalized after `base`. A real trade-off (repeats against the budget, a larger val against train size) goes to the interview.
- Requirement text stays close to the assignment; long passages are referenced by section number in `assignment.md`, not copied.
- Requirements that repeat across parts (formatting, submission, mandatory checks) live once in «Оформление и сдача»; the last stage checks them.

## 5. Finish

Propose syncing the approved plan using `$backlog-sync` (`.agents/skills/backlog-sync/SKILL.md`): the epic and the stage tasks on the board. Then show the user: the stages (one line each, with points), the decisions and the open questions. Next: `$new-lab` continues with the scaffold; after a re-plan, `$code-lab` on the next unchecked stage.
