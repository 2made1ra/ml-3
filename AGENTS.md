# ML-3 — Deep Learning labs

MSc Deep Learning course, semester 3. Use Codex for the project workflow.

## User approval

Before a change, explain in Russian which files or commands it involves, the intended result and where it will happen. Wait for the user's explicit approval. If the user has already approved the stated scope, carry it out. Ask again when the scope changes. A review or status request authorizes inspection and a report in chat.

This applies to edits by the main session and its subagents, notebook execution and writing outputs, dependency or data downloads, smoke runs, benchmarks, training, tuning, tracker or board writes, and changes to Git. Branch creation, commits, pushes and merges require authorization for that specific operation. Include the authorized files and commands in delegation briefs. Ask before writing a handoff or syncing the board if the current approval does not cover it.

Codex uses the built-in `@Browser` for web links, local previews, interaction checks and screenshots. Start preview servers with automatic browser opening disabled. A subagent that lacks `@Browser` returns the URL to the main session. If the main session also lacks it, report the pending check and URL. Do not launch another browser, including headless Chrome or Chromium. Use Local Codex for OpenDesign from the brief through generation. Report any availability error and wait for the user to request a different mode.

## Language and style

- Russian for chat, notebook text and conclusions, assignments, stage plans, board entries, reports, README, docs, commits, and lab code comments, docstrings and printed messages.
- English for agent briefs, specs, follow-up messages, reports to the main session and project instructions. Drafts for the user and text destined for lab deliverables stay in Russian. Keep ML terminology in English.
- Be concrete and brief. Name files, functions, commands and numbers. Choose the simplest solution that meets the assignment. Keep each fact in one place. Conclusions follow the author's guide in `.agents/skills/write-conclusion/style-guide.md`.

## Rules and skills

Read the relevant files before planning, editing or reviewing the corresponding work. Paths below are relative to the repository root.

| Work | Read |
| --- | --- |
| Lab source, data loading, training and tuning code, or notebook code | `.codex/rules/training-code.md` |
| Notebook cells, outputs, conclusions, Run all, or submission packaging | `.codex/rules/notebooks.md` |
| Evaluation protocol, stage plan, runs, hypotheses, experiment cards, EDA or result reports | `.codex/rules/experiments.md` |

Project skills live in `.agents/skills/<name>/SKILL.md`. A user may select a skill, name it as `$lab-flow` or ask for its goal in plain language. Read its instructions and resolve its scripts, templates and references from the specified paths. Custom roles live in `.codex/agents/<role>.toml`. Delegate through Codex by role name, include the lab directory and authorized scope, and send revisions to the existing agent. Follow the user's explicit model choice for a request. Otherwise use the role's configured effort and inherited model. The planner and numbers checker only inspect evidence and report in chat. Their tools inherit the parent sandbox. When an enforced read-only boundary is needed, start the parent review session with read-only permissions.

## Lab workflow

1. `$new-lab N` calls `$plan-lab` for the assignment transcript, interview and criteria, then prepares the environment, scaffold and stage plan. `task/assignment.md` holds the requirements. `task/task.md` owns decisions, stages, their status and handoff.
2. `eda-analyst` (medium) implements only `load_raw()`, the notebook EDA section and `reports/eda.md`. It relates findings to preprocessing, evaluation and hypotheses. The main session and user choose the pipeline.
3. `$code-lab` turns the agreed decisions into a spec. `lab-coder` (medium) implements it. The main session verifies the code and may make authorized one-line corrections after review. It delegates other lab source changes.
4. `experiment-planner` (xhigh, read-only) proposes the evaluation protocol after EDA. Each model starts from a reference configuration on protocol seeds (`base`). After `base` and each batch, the planner diagnoses the bottleneck and proposes hypotheses. The user chooses them. Send their feedback to the planner.
5. `$log-experiment` records a plan in `reports/experiments/<exp>.md` before the runs. `$tune` plans Optuna studies of scientific and nuisance hyperparameters when needed. `$train` gives the commands, machine and estimate for the variants × seeds. The user chooses who starts each full run. Codex can start an approved run on the Mac and monitor its process. The user starts PC runs.
6. Each run saves an immutable `runs/<exp>-<variant>-s<seed>/` snapshot. `$log-experiment` records the verdict after the runs. The decision rule is |Δ| > 2·SE, paired on common seeds. Follow the rules for independent confirmation and test-only-in-final evaluation in `.codex/rules/experiments.md`.
7. Act as a mentor. Before implementing a substantive point, explain the question, relevant math and tool choice with a small example, then agree on the approach. Discuss related plots together. Use `$write-conclusion` to explain the result and its limits and show the draft in chat. Wait for the user's agreement or revisions before writing the agreed text and moving on. Close the point only after checking its evidence. Compose the overall conclusion together from the accepted points and the user's own reflections. Keep accepted wording unless the user requests a change or the evidence changes. `numbers-checker` verifies handwritten numbers in EDA, cards and conclusions. The main session reviews each finding with its source.
8. `$lab-review` checks the result against the assignment and stage plan. Use `$pack-submission` to prepare the standalone preview and the detailed notebook in the companion archive. Verify an approved fresh Run All for each, including the detailed notebook from a clean extraction of the final archive. Keep each notebook's outputs and execution counts. Use `$prep-defense` before the defense.

`$lab-flow N` coordinates these steps. Use a fresh Codex conversation after a completed stage or batch; resume with `$continue-lab` from the lab branch. Record decisions and open questions in the authorized handoff before leaving. `$explain` answers questions at any stage. If a user-selected library, model or approach fails, report the failure and agree on the next step.

Save reusable theory and worked examples as you go in Git-tracked `notes/lab-N/`, linked from `notes/index.md`. Include the note, index and relevant assets in the point's approval request. Follow `$explain` for the portable Markdown format. Within that scope, update and verify notes as you work. Give a link and a brief update at each point. Reserve the user's review of the full set of notes for the final discussion alongside the overall conclusion. Track their acceptance separately. Keep study notes separate from submission artifacts. The user imports them into their own Obsidian vault.

Use Backlog.md for task tracking. `$backlog-sync` maps the approved stage plan to one parent task per lab and one child per stage in `backlog/tasks/`. The stage plan records scope, acceptance criteria and completion. Board IDs in the plan link the two. Reconcile differences with the user before updating either file. See `README.md` for the CLI.

## Files and environment

- The root `pyproject.toml` defines a uv workspace, torch indexes, dev dependencies and shared Ruff/ty settings. Root `uv.lock` and the ignored root `.venv/` are shared. Each `lab-N/pyproject.toml` declares that lab's dependencies. Use the skeleton in `.agents/skills/new-lab/templates/`.
- From the root, `uv sync --all-packages --locked` installs all lab dependencies and dev tools from the shared lock. After intentionally adding a new lab, update the member list in the lock with `uv lock` before the locked sync. From a lab, use `uv run` for commands and `uv add <package>` for additional dependencies. Keep exact workspace sync at the root. If labs require incompatible packages, record their conflict in root `[tool.uv]` and sync the intended member with `uv sync --package lab-N`.
- Python 3.13. PyTorch comes from PyPI on macOS (MPS) and the cu132 index on Linux (CUDA ≥ 13.2). Keep the locked torch version in new labs. A deliberate upgrade uses `uv lock --upgrade-package torch`. uv shares package files with its cache; `uv cache prune` releases unused items.
- Use the working `lab-N/lab-N.ipynb` as the basis for the detailed report in `lab-N.zip`. Include the complete external `src/`, data, runs, reports, README, environment files and separate retraining instructions. The standalone `submission/lab-N.ipynb` shows selected results, plots, brief code patterns and conclusions with saved outputs. Tell readers at the top to extract the ZIP and use its detailed notebook for Run All.
- Keep assignment originals, `assignment.md` and `task.md` under `task/`. Store studies in `runs/tune/<study>.db`. Generate card tables and `reports/results.md` through `src.report` from `runs/*/summary.json`. The local dataset cache, checkpoints and submission files belong in ignored `data/`, `artifacts/` and `submission/` inside the lab.
- Lab 1 predates the current protocol. Its notebook reads `runs/vN/` and `reports/iterations/` describes those runs. Keep those paths and its original CLI when reproducing the historical work.

## Machines and stack

- Default to the Mac M4 (16 GB, MPS) for the next labs. Use it for code, EDA, notebook execution, smoke runs and light training as approved. For heavy runs the Linux PC (Omarchy, RTX 4090, CUDA) is available by user decision. It receives the approved lab branch through Git.
- Use PyTorch by default, Lightning when chosen, or the stack required by the assignment. Device selection goes through `get_device()` (cuda → mps → cpu), including when passing it to other libraries. Plotly is the default plotting library. Use matplotlib/seaborn only when a library offers nothing else.
- Kaggle (`kagglehub`) and HF `datasets` sources are pinned in `src/data.py`. Seed every run with `seed_everything(cfg.seed)`. Record all hyperparameters in `Config`, the split and data fingerprint, Git commit and dirty flag, environment and peak memory in `summary.json`.
- MLflow is a dashboard using one local `~/.mlflow/mlflow.db` per machine. One lab = one MLflow experiment, with one parent run per research experiment and child runs per variant × seed. Use `TRACKER=mlflow|none`, `$mlflow-ui`, and optuna-dashboard for studies. Move run snapshots through approved Git operations and rebuild tracking via `uv run python -m src.sync_mlflow` when needed. Keep the MLflow DB on its machine.

## Checks

From the lab directory, run the checks covered by the approved scope. Assign each check once per unchanged input to a named owner. The main session reviews the diff, commands and evidence independently. Repeat affected checks after changes, failures or missing evidence. Keep commit hooks and the independent final notebook replays.

```bash
uv run ruff check src *.ipynb
uv run ruff format --check src
uv run ty check src
SMOKE=1 TRACKER=none uv run python -m src.train --exp base
```

The smoke example covers the baseline. For new training paths use their card arguments and exercise only validation data for evaluation. See `$code-lab` for selecting checks and `$train` for previewing commands and verifying snapshots. Lab 1's smoke command is `SMOKE=1 uv run python -m src.train --run smoke`. During scaffold creation, only the static checks apply until training code exists.

## Secrets

Use each tool's credential store on each machine. Kaggle uses `~/.kaggle/` (token files mode 600). HF uses its login command `uvx --from huggingface_hub hf auth login`. The active project permissions profile in `.codex/config.toml` denies reads from the listed credential paths. The user performs credential setup. Keep credentials, token files and any local `secrets.yaml` out of Git. Do not read, print, enter or request secret values, including through shell commands. Lab code lets libraries discover credentials. For 401/403 errors, check login on the relevant machine without inspecting the token. Gitleaks checks staged changes at commit time.

## Git

- Before each push, name the remote repository, destination branch and changes to be sent. Wait for the user's explicit authorization for that specific push. A status check, including «проверь отправку», permits inspection only. Approval of a commit or an earlier push does not authorize another push. If the user cancels, keep the changes local and do not retry or publish by another route without fresh authorization.
- Each lab works on `lab-N` from an up-to-date `main`. Create the approved branch before writing the scaffold. After packaging, get approval to push the lab branch and open a GitHub pull request targeting `main`. The user merges it on GitHub. Keep the lab branch.
- Keep code, tracked notebook outputs, run snapshots and reviewed reports in the lab branch. Preserve the user's local-only exclusions, including review files; only the approved project workflow files belong in the migration.
- Use Russian commit messages. Types are `feat(labN)`, `bug(labN)`, `docs(labN)`, `run(labN): <exp> — <verdict in words>` and `chore`. Commit source before a full run and snapshots after the result when authorized. The user approves each Git operation.
- Before committing, verify that datasets, checkpoints, `mlflow.db`, `mlruns/` and `mlartifacts/` are absent from the index. Keep notebook outputs with visible plots. Run the configured prek hooks for gitleaks, the 5 MB file limit and Ruff. Fix a failing check before committing.
