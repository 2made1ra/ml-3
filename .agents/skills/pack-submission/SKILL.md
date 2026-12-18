---
name: pack-submission
description: >-
  Prepare and verify a standalone preview and a companion archive with a detailed notebook. Use when the user prepares a lab for submission.
---

# $pack-submission

Usage: `$pack-submission [lab-N]`.

1. Review the assignment, the saved runs, and `.codex/rules/notebooks.md`. If `$lab-review` was not run, suggest it once. Prepare two notebooks based on the same saved results.

   - The standalone `submission/lab-N.ipynb` is a short preview. Include saved outputs for the main results and plots, brief code patterns, and the conclusions. At the top, tell readers to extract the full `lab-N.zip` and open its detailed notebook for Run All.
   - The notebook at `lab-N/lab-N.ipynb` inside the ZIP is the detailed report, based on the working notebook. Keep substantial analysis and demonstrations that help the reader follow the work. Keep implementation in the complete external `src/`, including training code. Use brief explanatory excerpts when the assignment calls for showing core training steps.
2. Use separate, fresh staging paths. The generic script prepares the notebook it receives and requires an explicit output path. It retains external imports, outputs, and original execution counts, and removes dev-only lines and markers. It validates its input and refuses to overwrite an existing notebook.

   ```bash
   uv run --locked --project lab-N python .agents/skills/pack-submission/pack.py lab-N/lab-N.ipynb -o <archive-staging>/lab-N/lab-N.ipynb
   ```

   For Lab 2 use `python prepare_submission.py <empty-preview-staging-lab-dir>` from `lab-2/` with its local environment to prepare the preview and its helper. Prepare the detailed notebook separately from the working notebook.

   Reserve `--inline-src` for a specifically requested legacy draft. It expands `from src.<module> import name` and requires a new execution. `--clear-outputs` explicitly makes a draft without results. Filtering dev-only cells can leave gaps in stored counts. Perform a real Run All before delivery and fix any validation issues by cell ID.
3. Include the detailed notebook, complete `src/`, data, saved runs, reports, README and reproducible environment files in the ZIP. Include a standalone lock or its approved equivalent. For a workspace lab, the environment export can use `uv export --package lab-N --no-dev --no-hashes -o <staging>/requirements.txt` with the required platform and package indexes documented in the README. Document kernel setup and replay from the extracted folder beside the inputs. Give separate instructions for retraining.
4. After approval, execute both notebooks independently in fresh kernels in clean staging directories using the saved results. Use only the companion archive's inputs for the detailed Run All and verify it from an empty directory into which the actual final ZIP has been extracted. For a self-contained locked uv project, run from the directory containing the notebook and its inputs.

   ```bash
   TRACKER=none uv run --locked jupyter nbconvert --to notebook --execute lab-N.ipynb --output-dir <verified-output-dir>
   ```

   Use an approved in-process `ipykernel` replay when a kernel subprocess cannot open sockets. Compare shared results, figures, and conclusions between the notebooks and check them against the saved runs. Preserve interactive Plotly outputs and matching static images. Review readability and check each executed file.

   ```bash
   uv run --locked --project lab-N python .agents/skills/pack-submission/pack.py --check <verified-output-dir>/lab-N.ipynb
   ```

   The check requires actual code cells with sequential counts from 1 through N and no saved errors. Preserve each notebook's own executed counts and outputs.
5. Deliver the executed standalone preview and the ZIP with the executed detailed notebook. Check archive integrity, required paths, and the teacher's naming and size limits. Report both files, any warnings, and the replay result. Keep local hand-in files in the ignored `submission/` directory.
