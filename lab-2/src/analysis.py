"""Замеры инференса, важность признаков и прогнозы по ручным профилям."""

import json
from pathlib import Path
from time import perf_counter
from typing import cast

import joblib
import numpy as np
import pandas as pd
import torch
from catboost import CatBoostClassifier
from sklearn.metrics import f1_score

from src.config import LABELS, METRIC, N_FOLDS
from src.data import CSV_PATH, TARGET, fingerprint, load_raw, load_splits
from src.lightautoml import _Preset
from src.lightautoml import _probabilities as lightautoml_probabilities
from src.results import RUNS_DIR, load_run
from src.train import _probabilities as catboost_probabilities

SEED = 42
THREADS = 4
REPEATS = range(1, 11)
CATBOOST_RUN = "h1-catboost-weights-s42"
LIGHTAUTOML_RUN = "h3-lightautoml-budget-s42"
RUNS = (CATBOOST_RUN, LIGHTAUTOML_RUN)
REPORT_DIR = Path("reports/part1")
PROB_COLUMNS = [f"prob_{label}" for label in LABELS]

FoldModel = CatBoostClassifier | _Preset


def _read_profiles(raw: pd.DataFrame, fields: list[str]) -> pd.DataFrame:
    profiles = pd.read_csv(REPORT_DIR / "manual_profiles.csv")
    groups = {
        f"{prefix}{i}": group
        for prefix, group in (
            ("T", "typical"),
            ("A", "alcohol"),
            ("V", "volatile"),
            ("U", "unusual"),
        )
        for i in range(1, 4)
    }
    if profiles.columns.tolist() != ["profile_id", "group", *fields]:
        raise ValueError("Ожидались profile_id, group и 11 исходных признаков")
    profiles = profiles.set_index("profile_id", verify_integrity=True)
    if profiles["group"].to_dict() != groups:
        raise ValueError("Нужно по три профиля с ожидаемыми идентификаторами в каждой группе")
    features = profiles[fields]
    if not np.isfinite(features.to_numpy()).all() or features.duplicated().any():
        raise ValueError("Ручные профили должны быть числовыми, конечными и уникальными")
    matches = features.astype(float).merge(raw[fields].astype(float), on=fields)
    if len(raw) != 1599 or not matches.empty:
        raise ValueError("Нужны все 1599 исходных строк без совпадений с ручными профилями")
    for group, field in (("alcohol", "alcohol"), ("volatile", "volatile acidity")):
        fixed_values = features.loc[profiles["group"] == group, :].drop(columns=field)
        if len(fixed_values.drop_duplicates()) != 1:
            raise ValueError(f"В группе {group} должен меняться только признак {field}")
    return features


def _load_oof(run_name: str, data_fingerprint: dict, expected: pd.DataFrame) -> pd.DataFrame:
    summary = json.loads((RUNS_DIR / run_name / "summary.json").read_text())
    if (
        summary["run_name"] != run_name
        or summary["device"] != "cpu"
        or summary["config"]["seed"] != SEED
        or summary["config"]["thread_count"] != THREADS
    ):
        raise ValueError(f"Настройки сохранённого запуска {run_name} отличаются от протокола")
    if any(summary["data"][key] != value for key, value in data_fingerprint.items()):
        raise ValueError(f"Отпечаток данных не совпал с запуском {run_name}")
    run = load_run(run_name)
    if run.predictions is None or not run.predictions["split"].eq("val").all():
        raise ValueError(f"В {run_name} ожидались только сохранённые прогнозы val")
    oof = run.predictions.set_index("row_id", verify_integrity=True).sort_index()
    pd.testing.assert_frame_equal(oof[["fold", "y_true"]], expected, obj=run_name)
    np.testing.assert_allclose(
        _macro_f1(oof["y_true"], oof["y_pred"]), run.metrics[f"val_{METRIC}"]
    )
    return oof


def _load_model(run_name: str, fold: int) -> FoldModel:
    directory = Path("artifacts") / run_name
    if run_name == CATBOOST_RUN:
        model = CatBoostClassifier()
        model.load_model(str(directory / f"fold_{fold}.cbm"))
        threads = model.get_param("thread_count")
    else:
        model = cast(_Preset, joblib.load(directory / f"fold_{fold}.joblib"))
        threads = model.cpu_limit
    if threads != THREADS:
        raise ValueError(f"В {run_name}, фолд {fold}, ожидалось ограничение на {THREADS} потока")
    return model


def _predict(model: FoldModel, features: pd.DataFrame) -> pd.DataFrame:
    if isinstance(model, CatBoostClassifier):
        return catboost_probabilities(model, features)
    return lightautoml_probabilities(model, model.predict(features).data, features.index)


def _macro_f1(y_true: pd.Series, y_pred: pd.Series) -> float:
    return f1_score(y_true, y_pred, labels=LABELS, average="macro", zero_division=0)


def _timings(
    models: dict[str, list[FoldModel]],
    val_frames: list[pd.DataFrame],
    batches: list[pd.DataFrame],
    oof: dict[str, pd.DataFrame],
) -> pd.DataFrame:
    timings = []
    for fold, (val, features) in enumerate(zip(val_frames, batches, strict=True), 1):
        for run_name in RUNS:
            model = models[run_name][fold - 1]
            warmup = _predict(model, features)
            saved = oof[run_name].loc[val.index]
            np.testing.assert_allclose(
                warmup.to_numpy(),
                saved[PROB_COLUMNS].to_numpy(),
                rtol=1e-6,
                atol=1e-8,
                err_msg=f"{run_name}, фолд {fold}: вероятности не совпали с сохранёнными",
            )
            np.testing.assert_array_equal(warmup.idxmax(axis=1), saved["y_pred"])
            for repeat in REPEATS:
                start = perf_counter()
                _predict(model, features)
                seconds = perf_counter() - start
                timings.append((run_name, fold, repeat, len(features), seconds))
    return pd.DataFrame(timings, columns=pd.Index(["run", "fold", "repeat", "n_rows", "seconds"]))


def _importance(
    models: dict[str, list[FoldModel]],
    batches: list[pd.DataFrame],
    y_true: pd.Series,
    baseline: dict[str, float],
) -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    rows = []
    # усложнение: одинаковые перестановки внутри фолдов, macro F1 по всем OOF-строкам сразу.
    for feature in batches[0].columns:
        for repeat in REPEATS:
            predictions: dict[str, list[pd.Series]] = {name: [] for name in RUNS}
            for i, features in enumerate(batches):
                shuffled = features.copy()
                shuffled[feature] = rng.permutation(features[feature].to_numpy())
                for name in RUNS:
                    probabilities = _predict(models[name][i], shuffled)
                    predictions[name].append(probabilities.idxmax(axis=1))
            for name in RUNS:
                score = _macro_f1(y_true, pd.concat(predictions[name], ignore_index=True))
                rows.append((name, feature, repeat, baseline[name], score, baseline[name] - score))
    columns = ["run", "feature", "repeat", "baseline_f1", "permuted_f1", "drop"]
    return pd.DataFrame(rows, columns=pd.Index(columns))


def _manual_predictions(models: dict[str, list[FoldModel]], profiles: pd.DataFrame) -> pd.DataFrame:
    rows = []
    features = profiles.reset_index(drop=True)
    for name in RUNS:
        for fold, model in enumerate(models[name], 1):
            probabilities = _predict(model, features).add_prefix("prob_")
            rows.append(probabilities.assign(run=name, profile_id=profiles.index, fold=fold))
    return pd.concat(rows, ignore_index=True)[["run", "profile_id", "fold", *PROB_COLUMNS]]


def main() -> None:
    """Воспроизводит анализ части I из локальных данных и моделей."""
    for path in (CSV_PATH, CSV_PATH.parent / "splits" / f"s{SEED}.json"):
        if not path.is_file():
            raise FileNotFoundError(f"Нужен локальный файл {path}")
    folds, test = load_splits(SEED)
    data_fingerprint = fingerprint(folds, test)
    val_frames = [val for _, _, val in folds]
    expected = (
        pd.concat(
            [
                val[[TARGET]].rename(columns={TARGET: "y_true"}).assign(fold=i)
                for i, val in enumerate(val_frames, 1)
            ],
            verify_integrity=True,
        )[["fold", "y_true"]]
        .sort_index()
        .rename_axis("row_id")
    )
    if len(expected) != 1087:
        raise ValueError("Ожидалось 1087 строк OOF")
    oof = {name: _load_oof(name, data_fingerprint, expected) for name in RUNS}

    batches = [val.drop(columns=TARGET).reset_index(drop=True) for val in val_frames]
    profiles = _read_profiles(load_raw(), batches[0].columns.tolist())
    y_true = pd.concat([val[TARGET] for val in val_frames], ignore_index=True)
    baseline = {name: _macro_f1(pred["y_true"], pred["y_pred"]) for name, pred in oof.items()}
    torch.set_num_threads(THREADS)
    models = {name: [_load_model(name, i) for i in range(1, N_FOLDS + 1)] for name in RUNS}
    timing = _timings(models, val_frames, batches, oof)
    importance = _importance(models, batches, y_true, baseline)
    manual = _manual_predictions(models, profiles)
    timing.to_csv(REPORT_DIR / "timing.csv", index=False)
    importance.to_csv(REPORT_DIR / "importance.csv", index=False)
    manual.to_csv(REPORT_DIR / "manual_predictions.csv", index=False)
    print(f"Сохранены замеры и прогнозы в {REPORT_DIR}")


if __name__ == "__main__":
    main()
