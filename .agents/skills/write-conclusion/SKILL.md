---
name: write-conclusion
description: >-
  Discuss each completed lab point with the user, draft its Russian conclusion in chat and agree on the wording before insertion. Compose the overall conclusion together. Use learn for the author's style edits.
---

# $write-conclusion

Usage: `$write-conclusion [target: cell / experiment / final] | learn`.

Work one question at a time. Explain the evidence as a mentor in chat. Keep the proposed notebook text separate, in the author's voice and in Russian.

## 1. Read the style

Read `style-guide.md` (next to this file) in full before the first draft. Reuse it for subsequent points while unchanged and in context. Section 14 «Author's edits» overrides the rest.

## 2. Collect facts

- Local conclusion: outputs of the cells above the insertion point (the EDA section: also `reports/eda.md`) and the data behind the plot — `runs/<run>/summary.json`, `history.csv`, `predictions.csv` (a Plotly output holds no readable numbers).
- Final conclusion: start with the assignment's main question, accepted local conclusions, `reports/results.md` and relevant decisions in the cards. Ask for the user's own take where it is missing. Never invent a reaction, personal experience or preference.
- Pick the few facts that support the point. For comparisons use the generated verdict and Δ ± SE where the agreed protocol supports them. With one observed cycle, state the observed difference and uncertainty limitation. Never infer significance from folds or rounded means. Trace a plot to its underlying output, run, card or MLflow data before quoting it.

## 3. Discuss and draft in chat

1. State the question and show the relevant result with its source. Explain a new concept with a small example when useful. Separate observations from possible explanations. Explain what the evidence leaves open and what decision follows.
2. Show the complete draft below the explanation. Combine related cells for one assignment point in one review. If a card is due, include its proposed interpretation and decision. For the final section, agree on the main argument with the user before drafting. Synthesize the accepted points without rewriting them. Include the lab's study notes for a single review via `$explain` in this final discussion.
3. Identify the file, target cell IDs or insertion anchors and any card section. Ask whether to save this wording or what to change. Wait for explicit agreement. A run approval, silence or an answer about the model alone does not approve the draft. Incorporate feedback in the user's words, flag factual conflicts and show the revised passage for approval. If the user supplied exact text and authorized saving it, respect that instruction.

- Local: `> **Вывод:**` + 1–3 paragraphs: result → contrast → cause → interpretation or next step. A short one fits on the `> **Вывод:**` line.
- Final: `## 1. Обзор результатов`, `## 2. Анализ ошибок`, `## 3. Возможные направления улучшения`, adapted to the assignment. Lists only in recommendations.
- Numbers: only the 2–4 the argument rests on, with the source's precision. The table or plot above holds the rest; never retell it row by row.
- At most one personal remark per conclusion. Terms, models, metrics and classes in backticks.

## 4. Save and verify

- With text and writes approved, replace the matching TODO or insert the accepted markdown after its evidence per `.codex/rules/notebooks.md`. Preserve other cells and outputs. For chat-only requests stop at the draft.
- Keep the notebook interpretation brief. Update the authorized study note via `$explain`, including any corrections. Reuse the same evidence for shared facts. During the lab, give a link and a brief update. Only the notebook and any due card text need wording approval at this point.
- At final review, distinguish acceptance of the notebook conclusion from acceptance of the study notes. The user may approve both together. If feedback covers only one, keep the other pending. Revisit accepted notebook text only if the user requests it or the supporting evidence changes.
- Use one read-only `numbers-checker` pass for the point's new cells, card and related EDA text, with the sources from step 2. Coordinate with `$log-experiment` and reuse the same checker for revisions via `followup_task`. Review mismatches yourself. Bring confirmed corrections back to the user before changing accepted text. Keep the independent `$lab-review` check.
- Report the agreed decision and where it was saved. For the authorized handoff, link the cell IDs in `task.md`. Reopen only affected passages after a source change, a factual correction or a user request.

## 5. Mode: learn

Use the author's actual revisions. Group recurring edits at the end of a stage. Skip patterns already reviewed. For in-chat revisions compare the visible draft with the user's wording directly. For file edits use step 1.

1. Diff the notebook's markdown cells: your draft (`HEAD` if the edits are uncommitted, else the commit before the user's edit commit) against the edited version. From the repo root:
   ```bash
   diff <(git show <rev>:lab-N/lab-N.ipynb | python3 .agents/skills/write-conclusion/scripts/markdown_cells.py -) <(python3 .agents/skills/write-conclusion/scripts/markdown_cells.py lab-N/lab-N.ipynb)
   ```
2. Keep style edits: wording, phrases the author removes or swaps, punctuation, length, structure. Skip corrections of facts and numbers: they are not style.
3. Show the proposed style changes and obtain approval. Append each new pattern to section 14 «Author's edits» of `style-guide.md` as a `Draft | Author | Lab` row. A pattern that contradicts an older section: fix that section too.
4. Tell the user in 2–3 lines which rules were added.
