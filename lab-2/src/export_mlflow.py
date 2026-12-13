"""Выгрузка основных запусков части I из локального MLflow для п. 3.5.В."""

import csv
import json
import sqlite3
from contextlib import closing
from pathlib import Path

RUN_NAMES = (
    "h1-catboost-weights-s42",
    "base-lightautoml-s42",
    "h3-lightautoml-budget-s42",
    "h4-lightautoml-no-tuned-s42",
)
MLFLOW_EXPERIMENT = "dl-lab-2"
IDENTITY_TAGS = ("experiment", "seed", "variant")
PARAMS = (
    "budget_sec",
    "loss_function",
    "eval_metric",
    "thread_count",
    "iterations",
    "depth",
    "learning_rate",
    "l2_leaf_reg",
    "early_stopping_rounds",
    "use_best_model",
    "weight_power",
    "task",
    "use_algos",
    "cpu_limit",
    "reader_n_jobs",
)
PACKAGES = ("catboost", "lightautoml", "lightgbm", "mlflow")
METRICS = ("val_f1_macro", "val_balanced_accuracy", "val_f1_weighted", "train_time_sec")
OPTIONAL_METRIC = "prediction_time_sec"


def _read_values(
    db: sqlite3.Connection, query: str, run_id: str, keys: tuple[str, ...]
) -> dict[str, str | float]:
    placeholders = ", ".join("?" for _ in keys)
    return dict(db.execute(f"{query} AND key IN ({placeholders})", (run_id, *keys)))


def _read_run(db: sqlite3.Connection, run_name: str) -> dict[str, str | float | None]:
    snapshot = Path("runs", run_name, "summary.json")
    run_id = json.loads(snapshot.read_text(encoding="utf-8"))["tracker_run"]
    run = db.execute(
        """
        SELECT r.name, r.run_uuid, e.name, r.status
        FROM runs AS r JOIN experiments AS e ON r.experiment_id = e.experiment_id
        WHERE r.run_uuid = ? AND e.name = ? AND e.lifecycle_stage = 'active'
          AND r.lifecycle_stage = 'active' AND r.status = 'FINISHED'
          AND EXISTS (
              SELECT 1 FROM tags
              WHERE run_uuid = r.run_uuid AND key = 'mlflow.parentRunId' AND value != ''
          )
        """,
        (run_id, MLFLOW_EXPERIMENT),
    ).fetchone()
    if run is None or run[0] != run_name:
        raise ValueError(f"В MLflow нет завершённого дочернего запуска {run_name} ({run_id})")

    version_tags = tuple(f"env.packages.{package}" for package in PACKAGES)
    tags = _read_values(
        db,
        "SELECT key, value FROM tags WHERE run_uuid = ?",
        run_id,
        (*IDENTITY_TAGS, *version_tags),
    )
    params = _read_values(db, "SELECT key, value FROM params WHERE run_uuid = ?", run_id, PARAMS)
    metrics = _read_values(
        db,
        "SELECT key, value FROM latest_metrics WHERE run_uuid = ? AND is_nan = 0",
        run_id,
        tuple(f"summary/{metric}" for metric in (*METRICS, OPTIONAL_METRIC)),
    )
    return {
        "run_name": run[0],
        "run_id": run[1],
        "mlflow_experiment": run[2],
        "status": run[3],
        **{tag: tags[tag] for tag in IDENTITY_TAGS},
        **{param: params.get(param) for param in PARAMS},
        **{
            f"{package}_version": tags[tag]
            for package, tag in zip(PACKAGES, version_tags, strict=True)
        },
        **{metric: metrics[f"summary/{metric}"] for metric in METRICS},
        OPTIONAL_METRIC: metrics.get(f"summary/{OPTIONAL_METRIC}"),
    }


def export() -> None:
    """Сохраняет выгрузку MLflow в reports/part1/mlflow.csv."""
    database = Path.home() / ".mlflow" / "mlflow.db"
    # усложнение: SQLite в режиме чтения исключает инициализацию и миграции трекера.
    with closing(sqlite3.connect(f"{database.as_uri()}?mode=ro", uri=True, autocommit=False)) as db:
        rows = [_read_run(db, run_name) for run_name in RUN_NAMES]

    output = Path("reports/part1/mlflow.csv")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    export()
