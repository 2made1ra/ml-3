---
name: lab-flow
description: >-
  Drive a whole lab end to end by calling the other skills in order — $new-lab, then for each stage of task/task.md its «Как» chain (eda-analyst, $code-lab, experiment-planner, $tune, $train, $log-experiment, $write-conclusion), closing the stage with [x], $backlog-sync and a board report, then $lab-review, $pack-submission, $prep-defense — one stage per fresh session (resumed by $continue-lab), hypotheses chosen with the user, changes approved before execution, one proposed commit per experiment. Use when the user wants Codex to lead the lab («веди лабу», «делай всё сам», «автопилот») or invokes $lab-flow.
---

# $lab-flow

Usage: `$lab-flow <lab number> [assignment file]`.

Read the referenced skill from `.agents/skills/<name>/SKILL.md` at each step. The workflow is described in `AGENTS.md` and `docs/workflow.md`. From the repository root run the read-only state helper:

```sh
bash .agents/skills/lab-flow/scripts/lab_state.sh . N
```

Replace `N` with the lab number. On a `lab-N` branch, omit the number to use the current lab.

## 1. Sessions

- Start a lab with `$lab-flow N`. In a fresh Codex chat in the same checkout, request `$continue-lab` to see the current stage and its next proposed action.
- Work through one stage per chat. For an experimental stage, hand off after each completed batch of selected hypotheses.
- Before handoff, propose recording decisions and open questions under «Решения» and «Неясности» in `task.md`. If the user declines, include the outstanding items in the chat summary. Report the current branch, stage, evidence and next step so the next session can resume.
- Read the current stage's assignment sections, open hypotheses, last card, notebook section and runs. Treat the state helper as a summary of these files.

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
4. Write the ticked ones (and free-text answers) into the stage in `task.md`, bullet «Гипотезы»: `- [ ] H<n> (<категория>): <изменение> → <ожидаемый эффект> · reports/experiments/h<n>.md`; then `$log-experiment plan h<n>` for each. After its results: `- [x] H<n> …: <вердикт>`.
5. Never start an experiment on a hypothesis that is not in the list.

## 3. Steps

1. **Start:** no `task.md` → `$new-lab N <file>` (no assignment file → ask for it, `docs/workflow.md`, section 0). Branch `lab-N`, transcript, interview, `task.md`, board, scaffold; then the «Дальше» line.
2. **The current stage** (the first `### [ ]`). Use `$backlog-sync` to move its task to `In Progress` after approval. Then its «Как» chain, step by step, e.g. `$code-lab stage K` → `$tune` → `$train` → `$log-experiment` → `$write-conclusion`. Where to start inside it: the state block (runs per experiment and cards listed in «Результаты», open «Гипотезы», `TODO (этап K` left in the notebook, uncommitted files). Ambiguous → say what you see and ask. A subagent in «Как» is called with `spawn_agent` and the named project role. Give it the inputs from its role instructions and the scope already approved. Use `followup_task` for revisions.
   - The data stage: `eda-analyst` → its «Главное» and pipeline forks to the user (one question in chat, recommendation first) → the decisions to «Решения» → `$code-lab` for the pipeline and the input-independent baseline → `experiment-planner`, mode `protocol` → its forks to the user → «Протокол экспериментов» in `task.md`.
   - Experiment stages loop in batches: `base` and the pick (section 2) → for each ticked one: `$code-lab` if code changes → `$tune` or `$train` → `$log-experiment` → tick it. A winner picked among > 2 variants, from a study or from screening gets its `<exp>-check` (`$train`, `$log-experiment`) before it becomes the reference. After the batch, compare with «Готово, когда»: the next batch, or, once it holds, the final runs (`$log-experiment plan final` → `$train final` → `$log-experiment final`) and `$write-conclusion`.
3. **Close the stage:** check every item of «Готово, когда» with evidence (file, run, cell). All hold → tick `[x]`, fill «Результаты», `$backlog-sync` with a final summary on the stage task, write the handoff, propose a commit and then a push (section 2), then the «Дальше» line. Some item fails → identify it and propose the fix.
4. **Finish** (stage «Итоговые выводы и сдача»; `$lab-review` and what follows run in their own fresh session):
   - `$write-conclusion` for «Итоговые выводы».
   - `$lab-review`.
   - Fixes from the review via `$code-lab`, one finding at a time.
   - Run all: Codex runs `uv run jupyter nbconvert --to notebook --execute --inplace lab-N.ipynb` from `lab-N/`.
   - `$pack-submission` + the size limit from «Оформление и сдача».
   - Offer to commit the lab branch, then offer to push (section 2).
   - `$write-conclusion learn` on the user's edits of the conclusions made during the lab, if any (a commit with their edits or uncommitted changes).
   - After the approved push, open a GitHub pull request into `main` with the user’s approval. Give the user the link to review and merge. Keep the lab branch.
   - `$prep-defense`.

## 4. Rules

- Never shortcut a skill: its checks, smoke, sanity checks and questions all run.
- A step fails (error, failed check, a run worse than the input-independent baseline) → diagnose the cause and present the proposed fix via `$code-lab исправь: …`. Obtain approval before changing anything.
- A model, library or approach the user chose does not work → stop and decide with the user. Never switch to a fallback alone, even one named in `task.md`.
- Numbers only from `runs/`, notebook outputs or MLflow; tables only generated by `src.report`. Noise floor, decision rule, test only in final runs: `.codex/rules/experiments.md`.
