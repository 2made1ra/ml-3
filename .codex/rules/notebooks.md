# Notebooks

- The notebook is the submission: EDA, config, plots, tables, conclusions. Models, datasets and training loops live in `src/`. One-off code (a plot, a table) may stay in a cell.
- Code cells follow "Simplicity" and "Docstrings and comments" in `.codex/rules/training-code.md`.
- Training results come from `runs/`: `load_run` and `plot_curves`, `plot_confusion` for one run; `load_runs`, `summarize` (`src/report.py`) and `plot_seeds` for experiment tables and comparisons, so every number in a table is computed, not typed. Test appears only in the final-runs section. A training cell is allowed only behind `RUN_TRAINING = False` and with `cfg = Config(...).smoke_if_needed()`.
- Import from `src` only as `from src.<module> import name[, name as alias]`. `import src.x` and `from src import x` break `$pack-submission`.
- Mark dev-only lines with a trailing `# dev-only` (e.g. the autoreload lines; use `get_ipython().run_line_magic(...)`, not `%` magics: they take the trailing comment as an argument). Packing removes them.
- A cell whose first line is `# user-owned` is the user's code: never edit it without an explicit request (see `.codex/rules/training-code.md`).
- Identify each authorized cell by ID. Apply a targeted patch, or use the installed nbformat library to update only that cell or insert a new cell at the specified position. Preserve other cells, IDs, metadata, execution counts and outputs. Compare the changed cells with the spec before finishing.
- Smoke-test a copy, never the original: `SMOKE=1 uv run jupyter nbconvert --to notebook --execute lab-N.ipynb --output-dir <scratchpad>`.
- Sections follow the assignment's sections with their original numbering (`## 1.2 ...`, see `task/assignment.md`). Teacher-required cells and formatting: «Оформление и сдача» in `task/task.md`.
- A conclusion is a markdown cell `> **Вывод:** ...` right after the plot or table it describes. Written via `$write-conclusion`.
- Use Plotly with a title and axis labels. Train and val curves share one plot. Store the figure in the notebook outputs. Use the built-in Codex browser (@Browser) for visual review. Choose a renderer that does not launch an external browser, including headless Chromium, during execution or export.

For readers that cannot display interactive Plotly, include a static image of the same figure. If the static export requires a browser, use the built-in browser to export the Plotly figure. For a fresh execution of archived lab-1 in Codex, work in a scratch copy and set its legacy Plotly renderer in the copied src/plots.py to plotly_mimetype before running the notebook. Leave the historical notebook and its saved images intact.
