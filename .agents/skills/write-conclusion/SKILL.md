---
name: write-conclusion
description: >-
  Draft a lab conclusion in the author's personal voice (Russian) — a local conclusion after a plot, table or training result, or the notebook's final section; `learn` mode turns the author's edits of drafts into style rules. Use when the user asks to write a conclusion, conclusions, summary or lab results, or after the user edited conclusions.
---

# $write-conclusion

Usage: `$write-conclusion [target: cell / experiment / final] | learn`.

A draft the user will edit. It must sound like the author and rest only on real numbers. The output is Russian; the "Communication style" section of `AGENTS.md` does not apply to it — `style-guide.md` does.

## 1. Read the style

Read `style-guide.md` (next to this file) in full before writing. Its section 14 «Author's edits» overrides the rest.

## 2. Collect facts

- Local conclusion: outputs of the cells above the insertion point (the EDA section: also `reports/eda.md`) and the data behind the plot — `runs/<run>/summary.json`, `history.csv`, `predictions.csv` (a Plotly output holds no readable numbers).
- Final conclusion: `task/task.md` (what was required), `reports/results.md`, the cards `reports/experiments/*.md` (decisions, failures, rejected ideas — the best material for honest personal remarks).
- Pick 2–4 concrete facts with numbers; a comparison takes Δ ± SE and the verdict from the generated tables, never a difference of two means by eye. If a plot has no data in `runs/`, ask the user what it shows or use MLflow / the cards. Never invent numbers or events that did not happen.

## 3. Write

- Local: `> **Вывод:**` + 1–3 paragraphs: result → contrast → cause → interpretation or next step. A short one fits on the `> **Вывод:**` line.
- Final: `## 1. Обзор результатов`, `## 2. Анализ ошибок`, `## 3. Возможные направления улучшения`, adapted to the assignment. Lists only in recommendations.
- Numbers: only the 2–4 the argument rests on, with the source's precision. The table or plot above holds the rest; never retell it row by row.
- At most one personal remark per conclusion. Terms, models, metrics and classes in backticks.

## 4. Insert

- Name the target notebook and cell, obtain approval and insert a markdown cell right after the related cell following the cell-level procedure in `.codex/rules/notebooks.md`, unless the user asked to see it in chat.
- Use `spawn_agent` with role `numbers-checker` on the inserted cells. Provide sources from step 2. Confirm each mismatch yourself, fix the confirmed ones.
- Tell the user which spots to check: hedged interpretations and the personal remark (they must confirm it matches their experience). After they edit, run `learn` before their edits are committed.

## 5. Mode: learn

The author's edits are the best style signal. Run it after the user edits conclusions; `$lab-flow` runs it once more at the lab's end.

1. Diff the notebook's markdown cells: your draft (`HEAD` if the edits are uncommitted, else the commit before the user's edit commit) against the edited version. From the repo root:
   ```bash
   diff <(git show <rev>:lab-N/lab-N.ipynb | python3 .agents/skills/write-conclusion/scripts/markdown_cells.py -) <(python3 .agents/skills/write-conclusion/scripts/markdown_cells.py lab-N/lab-N.ipynb)
   ```
2. Keep style edits: wording, phrases the author removes or swaps, punctuation, length, structure. Skip corrections of facts and numbers: they are not style.
3. Show the proposed style changes and obtain approval. Append each new pattern to section 14 «Author's edits» of `style-guide.md` as a `Draft | Author | Lab` row. A pattern that contradicts an older section: fix that section too.
4. Tell the user in 2–3 lines which rules were added.
