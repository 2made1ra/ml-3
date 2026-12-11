---
name: pack-submission
description: >-
  Build one submission ipynb with the imported src/ modules inlined. Use when the user prepares a lab for submission or asks for a single notebook file.
---

# $pack-submission

Usage: `$pack-submission [lab-N] [--clear-outputs]`.

1. If `$lab-review` was not run, suggest it once.
2. Pack:
   ```bash
   uv run --project lab-N python .agents/skills/pack-submission/pack.py lab-N/lab-N.ipynb
   ```
   Output: `lab-N/submission/lab-N.ipynb`, outputs kept; rename it if «Оформление и сдача» in `task/task.md` sets a file name (`-o`). `--clear-outputs` only if the user wants to submit without them. `submission/` is gitignored: hand-in files stay local, the repo keeps only `lab-N.ipynb`.
3. `Error:` from the script means an import convention is broken (`.codex/rules/notebooks.md`). Fix the import with the user's consent; never work around the script.
4. After approval, smoke-test: copy the packed notebook and the needed `runs/` and `data/` files into an empty scratchpad folder (no `src/` next to it) and run `SMOKE=1 uv run --project <lab-N path> jupyter nbconvert --to notebook --execute lab-N.ipynb --output-dir out` there. EDA data downloads into that folder or needs a path — check `data.py`.
5. Report to the user: file path, script warnings, smoke result. For a rerunnable submission, identify the inputs the notebook reads and agree on the accompanying archive or embedded snapshots required by the assignment. An archive to re-run gets the environment as `requirements.txt`: `uv export --package lab-N --no-dev --no-hashes -o <dir>/requirements.txt` (the lab's `pyproject.toml` alone is not standalone in the workspace; on Linux, torch needs `--extra-index-url https://download.pytorch.org/whl/cu132`).

How it works: at the first `from src.x import ...`, cells with `src/x.py` and its `src` dependencies are inserted (each module once, dependencies first); `as` aliases become assignments; `# dev-only` lines, `# user-owned` markers and `if __name__ == "__main__":` blocks are removed.
