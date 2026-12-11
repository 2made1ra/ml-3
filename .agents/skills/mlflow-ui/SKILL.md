---
name: mlflow-ui
description: >-
  Start, stop or check the local MLflow UI on this machine's DB (~/.mlflow/mlflow.db) in the background. Use when the user wants to see runs and curves in MLflow, asks to raise or restart MLflow, or after $train and sync_mlflow to look at results.
---

# $mlflow-ui

Usage: `$mlflow-ui [start|stop|status|restart] [--port N]`.

One script does it: `.agents/skills/mlflow-ui/scripts/mlflow_ui.sh`. It runs `mlflow ui` from the shared uv workspace env (repo root) on `~/.mlflow/mlflow.db` (all labs, lab = experiment), in the background, on `127.0.0.1:5050` (5000 is taken by AirPlay on macOS). PID and port: `~/.mlflow/ui.pid`, log: `~/.mlflow/ui.log`.

```bash
.agents/skills/mlflow-ui/scripts/mlflow_ui.sh start     # default; no-op if already running
.agents/skills/mlflow-ui/scripts/mlflow_ui.sh status
.agents/skills/mlflow-ui/scripts/mlflow_ui.sh stop
.agents/skills/mlflow-ui/scripts/mlflow_ui.sh restart --port 5051
```

- The default action is `start`. Propose starts, stops and restarts before executing them. Give the printed URL. Use only `@Browser` to open it if requested; report the URL if the built-in browser is unavailable.
- The DB is per machine. Runs from the other machine appear after `git pull && uv run python -m src.sync_mlflow` (`AGENTS.md`, "Stack").
- If `MLFLOW_TRACKING_URI` points to a remote server, the script is not needed.
