"""Выгрузка запусков из локального MLflow для пп. 3.5.В и 4.5.В."""

import argparse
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
FINAL_RUN_NAMES = (
    "final-catboost-weights-s42",
    "final-lightautoml-budget-s42",
    "final-autogluon-s42",
)
PART2_RUN_NAMES = (
    "base-catboost-s42",
    "base-lightautoml-s42",
    "base-autogluon-s42",
    "h1-catboost-weights-s42",
    "h2-catboost-smote-s42",
    "h3-lightautoml-budget-s42",
    "h4-lightautoml-no-tuned-s42",
    "h5-autogluon-s42",
    "h6-autogluon-s42",
    *FINAL_RUN_NAMES,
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
PART2_PARAMS = (
    "reference",
    "smote_max_multiplier",
    "smote_k_neighbors",
    "gpu_ids",
    "problem_type",
    "tuning_data",
    "feature_generator",
    "presets",
    "fit_weighted_ensemble",
    "num_cpus",
    "num_gpus",
    "fit_strategy",
    "num_bag_folds",
    "num_stack_levels",
    "dynamic_stacking",
    "refit_full",
    "calibrate",
    "excluded_model_types",
    "label_count_threshold",
    "random_state",
)
AUTOGLUON_VERSION_TAG = "env.packages.autogluon.tabular"
FINAL_METRICS = (
    "test_f1_macro",
    "test_balanced_accuracy",
    "test_f1_weighted",
    "inference_time_sec",
)


def _read_values(
    db: sqlite3.Connection, query: str, run_id: str, keys: tuple[str, ...]
) -> dict[str, str | float]:
    placeholders = ", ".join("?" for _ in keys)
    return dict(db.execute(f"{query} AND key IN ({placeholders})", (run_id, *keys)))


def _read_run(
    db: sqlite3.Connection, run_name: str, part: int = 1
) -> dict[str, str | float | None]:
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
    tag_keys = (*IDENTITY_TAGS, *version_tags)
    param_keys = PARAMS
    required_metrics = METRICS
    if part == 2:
        tag_keys = (*tag_keys, AUTOGLUON_VERSION_TAG)
        param_keys = (*PARAMS, *PART2_PARAMS)
        if run_name in FINAL_RUN_NAMES:
            required_metrics = (*METRICS, *FINAL_METRICS)
    tags = _read_values(
        db,
        "SELECT key, value FROM tags WHERE run_uuid = ?",
        run_id,
        tag_keys,
    )
    params = _read_values(
        db, "SELECT key, value FROM params WHERE run_uuid = ?", run_id, param_keys
    )
    metrics = _read_values(
        db,
        "SELECT key, value FROM latest_metrics WHERE run_uuid = ? AND is_nan = 0",
        run_id,
        tuple(f"summary/{metric}" for metric in (*required_metrics, OPTIONAL_METRIC)),
    )
    missing = [metric for metric in required_metrics if f"summary/{metric}" not in metrics]
    if missing:
        raise ValueError(f"В MLflow у запуска {run_name} нет метрик {', '.join(missing)}")
    row = {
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
    if part == 2:
        row.update(
            {
                "autogluon.tabular_version": tags[AUTOGLUON_VERSION_TAG],
                **{param: params.get(param) for param in PART2_PARAMS},
                **{metric: metrics.get(f"summary/{metric}") for metric in FINAL_METRICS},
            }
        )
    return row


def export(part: int = 1) -> None:
    """Сохраняет выгрузку MLflow в каталог выбранной части."""
    database = Path.home() / ".mlflow" / "mlflow.db"
    run_names = RUN_NAMES if part == 1 else PART2_RUN_NAMES
    # усложнение: SQLite в режиме чтения исключает инициализацию и миграции трекера.
    with closing(sqlite3.connect(f"{database.as_uri()}?mode=ro", uri=True, autocommit=False)) as db:
        rows = [_read_run(db, run_name, part) for run_name in run_names]

    output = Path(f"reports/part{part}/mlflow.csv")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Выгрузка запусков из локального MLflow")
    parser.add_argument("--part", type=int, choices=(1, 2), default=1, help="часть лабораторной")
    export(parser.parse_args().part)
