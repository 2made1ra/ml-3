---
name: lab-flow
description: >-
  Guide a Deep Learning lab one stage or batch per chat. Use for $lab-flow or «веди лабу». Coordinate the project skills, discuss each result and conclusion with the user, then hand off to $continue-lab.
---

# $lab-flow

Usage: `$lab-flow <lab number> [assignment file]`.

Read each relevant `.agents/skills/<name>/SKILL.md` on first use. Reuse it while unchanged and in context. The workflow is described in `AGENTS.md` and `docs/workflow.md`. From the repository root run the read-only state helper:

```sh
bash .agents/skills/lab-flow/scripts/lab_state.sh . N
```

Replace `N` with the lab number. On a `lab-N` branch, omit the number to use the current lab.

## 1. Sessions

- Start a lab with `$lab-flow N`. In a fresh Codex chat in the same checkout, request `$continue-lab` to see the current stage and its next proposed action.
- Work through one stage per chat. For an experimental stage, hand off after each completed batch of selected hypotheses.
- At a planned pause or handoff, use the current stage in `task.md` with approval. Keep one short «Продолжить» line with the current question, what was accepted and checked, evidence and note links, and the next unresolved decision or action. Include relevant cell IDs. Update the line in place and retire it once resolved. Leave the conclusion text in the notebook. If a write is declined, give the handoff in chat. Follow `$continue-lab` on resume.
- Use the state helper once on intake. Read the current assignment points, relevant decisions, open hypotheses, last card and matching cells and runs. Reuse unchanged material already in context. For large outputs inspect IDs, selected columns or aggregates first. Reserve a full notebook review for `$lab-review`.

### Working through a point

- Start with the question and the decision it informs. Before implementation, walk through one small example, explain the relevant math and why the proposed tool fits, and agree on the approach. Propose the related files, commands and checks together when known. Retain separate approvals for Git operations, full launches and the wording of conclusions.
- Include `notes/index.md`, the relevant `notes/lab-N/` topic and any assets in that scope. Follow `$explain` to capture the theory before a run and update the same note with the result and limitations. Share a link and a short description of the change. Defer the user's review of the notes to the lab's final discussion. It does not block the next point or stage.
- At each meaningful result (EDA finding, baseline, hypothesis or comparison), invoke `$write-conclusion` immediately, even mid-stage. Group closely related plots answering the same question. Show the proposed local text and any card decision together. Pause for feedback before moving to the next point. An approved batch can finish computing together.
- Reuse the accepted wording for review and packaging. If later evidence affects it, reopen only that point with the source and proposed revision. Technical setup without an analytical result needs no conclusion.

## 2. User decisions and approvals

Use the approval rule in `AGENTS.md` throughout this workflow, including delegated work. A request to lead, start or resume a lab lets Codex inspect the current state and propose a step. For each change, show the files or command, purpose and expected effect, and wait for the user's approval of that action. An already approved action can proceed. Ask again for scope changes, file edits outside that action, a run, board updates, branch changes, commits, pushes and merges when those actions have not been explicitly approved. Keep approvals for distinct Git actions separate.

Discuss open choices in the `$plan-lab` interview, preprocessing after EDA, protocol and hypothesis selection, code-design forks and the Optuna analysis. A failure of a chosen model, library or approach goes back to the user. On «Стоп», report the state and stop.

Propose commits at these checkpoints so full runs identify a clean code revision. Use the types and checks under “Git” in `AGENTS.md`.

- Before a full run (`$train`, `$tune`), if code changed: `feat(labN): H<n> — <изменение>` (or `bug(labN)` for a fix).
- After its `$log-experiment`: `run(labN): <exp> — <суть>: <вердикт>` (e.g. `run(lab2): h3 — label smoothing 0.1: в пределах шума`) with its `runs/` (or `runs/tune/<study>.db`) and `reports/`. Body: the hypothesis, the variants, the decision. No measured numbers: they live in the card (`.codex/rules/experiments.md`, «Logging»).
- Other work (notebook sections, conclusions, `task.md`): `docs(labN): …` when the stage closes.
- At stage close, offer a push to share the stage plan and board. After packaging, propose a pull request into `main`.

### Hypotheses

Codex proposes from a diagnosis, the user picks (`.codex/rules/experiments.md`, «Hypotheses»). At the start of an experiment stage and after each closed batch:

1. Noise floor first: the stage's model has no `base` runs → `$log-experiment plan base` → `$train base` → `$log-experiment base`. This protocol step precedes hypothesis selection. Show the reference and secure approval for the run.
2. Diagnosis and menu: the `experiment-planner` subagent, mode `hypotheses` (brief: its «Input»). It returns the bottleneck with numbers and files, the menu and what it did not offer.
3. Give the diagnosis in one or two sentences. List the planner's options by category with a short identifier, mechanism, expected Δ against MDE and cost. Ask which identifiers the user selects. They may select several, decline or add free-text ideas. Send remarks back to the same planner using `followup_task`, then present its revision.
4. Write the selected options and free-text ideas into «Гипотезы» in `task.md` as `- [ ] H<n> (<категория>): <изменение> → <ожидаемый эффект> · reports/experiments/h<n>.md`. Run `$log-experiment plan h<n>` for each. Tick the item with its verdict after the conclusion is accepted and checked.
5. Never start an experiment on a hypothesis that is not in the list.

## 3. Steps

1. **Start:** no `task.md` → `$new-lab N <file>` (no assignment file → ask for it, `docs/workflow.md`, section 0). Branch `lab-N`, transcript, interview, `task.md`, board, scaffold; then the «Дальше» line.
2. **The current stage** (the first `### [ ]`). Use `$backlog-sync` to move its task to `In Progress` after approval. Resume its «Как» chain at the first pending point. Check «Результаты», open «Гипотезы», notebook TODOs and uncommitted files. A saved run can still need a discussion. If ambiguous, say what you see and ask. Delegate via `spawn_agent` with the named project role, required inputs and approved scope. Use `followup_task` for revisions.
   - Data: `eda-analyst` → discuss findings via `$write-conclusion` and agree on preprocessing → record «Решения» → `$code-lab` for the pipeline and input-independent baseline → interpret it together → `experiment-planner` in `protocol` mode → discuss and record «Протокол экспериментов».
   - Experiments: `base` and hypothesis selection (section 2) → `$code-lab` if needed → `$tune` or `$train` → `$log-experiment` including the point's `$write-conclusion`. Confirm a winner from > 2 variants, a study or screening via `<exp>-check` before adopting it. Compare with «Готово, когда» after each batch. Run `final` only once all model choices are frozen, following the same plan → run → interpret sequence.
3. **Close the stage:** verify «Готово, когда» with evidence and check that each required interpretation was accepted and verified. For a pending point, resume there. Otherwise tick `[x]`, fill «Результаты», use `$backlog-sync` with a short summary, write the handoff, propose a commit and then a push (section 2), then the «Дальше» line. Obtain approval for each uncovered action.
4. **Finish** (stage «Итоговые выводы и сдача»; `$lab-review` and what follows run in their own fresh session):
   - Use `$write-conclusion final` for the joint overall conclusion and the user's review of the lab's study notes as a set. Track which part still needs feedback. Before generating either submission copy, confirm the final notebook text. Leave notes out of both copies.
   - `$lab-review` for the working report. Keep checks requiring packaged files pending until both final artifacts exist.
   - Fixes from the review via `$code-lab`, one finding at a time.
   - Verify the working notebook if its code or inputs changed since the last approved replay. Use `$pack-submission` for both independent fresh Run All checks, including the detailed notebook from the final ZIP. Check the size limit in «Оформление и сдача».
   - Offer to commit the lab branch, then offer to push (section 2).
   - `$write-conclusion learn` for any remaining author edits, including changes expressed in chat.
   - After the approved push, open a GitHub pull request into `main` with the user’s approval. Give the user the link to review and merge. Keep the lab branch.
   - `$prep-defense`.

## 4. Rules

- Apply each skill's checks to the relevant changes. Reuse evidence for unchanged inputs as specified in `$code-lab`. Keep the final review and delivery checks independent.
- A step fails (error, failed check, a run worse than the input-independent baseline) → diagnose the cause and present the proposed fix via `$code-lab исправь: …`. Obtain approval before changing anything.
- A model, library or approach the user chose does not work → stop and decide with the user. Never switch to a fallback alone, even one named in `task.md`.
- Numbers only from `runs/`, notebook outputs or MLflow; tables only generated by `src.report`. Noise floor, decision rule, test only in final runs: `.codex/rules/experiments.md`.
