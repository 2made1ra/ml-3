"""Итоговая оценка сохранённых моделей на общем test."""

from __future__ import annotations

import json
from dataclasses import replace
from functools import partial
from pathlib import Path
from time import perf_counter
from typing import (
    TYPE_CHECKING,  # dev-only
    cast,
)

import numpy as np
import pandas as pd
import torch
from catboost import CatBoostClassifier
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from threadpoolctl import threadpool_limits

from src.analysis import PROB_COLUMNS, REPORT_DIR, THREADS, FoldModel, _load_model, _read_profiles
from src.analysis import _predict as _predict_part1
from src.config import LABELS, METRIC, SEEDS, Config
from src.data import CSV_PATH, DATASET, TARGET, fingerprint, load_raw, load_splits
from src.lightautoml import _Preset
from src.plots import plot_confusion
from src.report import classification_metrics
from src.results import RUNS_DIR, save_run
from src.tracking import Tracker, init_tracker
from src.utils import is_smoke, seed_everything

if TYPE_CHECKING:  # dev-only
    from autogluon.tabular import TabularPredictor  # dev-only


SOURCES = {
    "catboost-weights": ("", "h1", "base/catboost"),
    "lightautoml-budget": ("final/catboost-weights", "h3", "base/lightautoml"),
    "autogluon": ("final/catboost-weights", "base", ""),
}


def _source_config(cfg: Config) -> Config:
    if not cfg.is_final or cfg.variant not in SOURCES:
        raise ValueError("Для final нужны catboost-weights, lightautoml-budget или autogluon")
    reference, source_exp, source_ref = SOURCES[cfg.variant]
    source = Config(experiment=source_exp, variant=cfg.variant, reference=source_ref, seed=SEEDS[0])
    smoke = is_smoke()
    expected = replace(
        source,
        experiment="final",
        reference=reference,
        smoke=smoke,
        tracker="none" if smoke else source.tracker,
    )
    if cfg != expected:
        raise ValueError(
            f"Для final/{cfg.variant} нужны seed 42, ref={reference!r} и параметры исходного рана"
        )
    return source


def _load_oof(source: Config, data: dict, vals: list[pd.DataFrame]) -> tuple[dict, pd.DataFrame]:
    directory = RUNS_DIR / source.run_name
    summary = json.loads((directory / "summary.json").read_text())
    if (
        summary["run_name"] != source.run_name
        or summary["device"] != "cpu"
        or summary["config"] != source.parameters()
    ):
        raise ValueError(f"Настройки {source.run_name} отличаются от протокола")
    # У H1 в слепке есть статистика балансировки поверх общих хешей разбиений.
    if any(summary["data"][key] != value for key, value in data.items()):
        raise ValueError(f"Отпечаток данных не совпал с запуском {source.run_name}")
    # pandas 2.3 поддерживает round_trip, хотя параметр пропущен в аннотации.
    oof = pd.read_csv(directory / "predictions.csv", float_precision="round_trip")  # ty: ignore[no-matching-overload]
    oof = oof.set_index("row_id", verify_integrity=True)
    expected = (
        pd.concat(
            [
                val[[TARGET]].rename(columns={TARGET: "y_true"}).assign(fold=i)
                for i, val in enumerate(vals, 1)
            ],
            verify_integrity=True,
        )[["fold", "y_true"]]
        .sort_index()
        .rename_axis("row_id")
    )
    if len(expected) != 1087 or not oof["split"].eq("val").all():
        raise ValueError(f"В {source.run_name} ожидались 1087 сохранённых прогнозов val")
    pd.testing.assert_frame_equal(
        oof[["fold", "y_true"]].sort_index(), expected, obj=source.run_name
    )
    for metric, value in classification_metrics(oof).items():
        np.testing.assert_allclose(value, summary["metrics"][f"val_{metric}"])
    return summary, oof


def _load_autogluon(fold_path: Path) -> TabularPredictor:
    from autogluon.tabular import TabularPredictor

    model = TabularPredictor.load(str(fold_path))
    persisted = model.persist(models="best", with_ancestors=True, max_memory=None)
    for name in persisted:
        child = model._trainer.load_model(name).model
        if isinstance(child, CatBoostClassifier):
            # усложнение: AutoGluon вызывает CatBoost.predict_proba без лимита потоков.
            child.predict_proba = partial(child.predict_proba, thread_count=THREADS)
        elif isinstance(child, (RandomForestClassifier, ExtraTreesClassifier)):
            # усложнение: леса AutoGluon сохраняют n_jobs=-1, даже если fit ограничен четырьмя CPU.
            child.set_params(n_jobs=THREADS)
    return model


def _predict(model: FoldModel | TabularPredictor, features: pd.DataFrame) -> pd.DataFrame:
    if isinstance(model, CatBoostClassifier):
        return _predict_part1(model, features)
    if isinstance(model, _Preset):
        # LightAutoML использует позиционные индексы во внутреннем pipeline.
        return _predict_part1(model, features.reset_index(drop=True)).set_axis(features.index)

    from src.autogluon import _probabilities

    result = cast(pd.DataFrame, model.predict_proba(features))
    return _probabilities(model, result, features.index)


def _verify_and_warm(
    models: list[FoldModel | TabularPredictor], vals: list[pd.DataFrame], oof: pd.DataFrame
) -> None:
    for i, (model, val) in enumerate(zip(models, vals, strict=True), 1):
        probabilities = _predict(model, val.drop(columns=TARGET))
        saved = oof.loc[val.index]
        np.testing.assert_allclose(
            probabilities.to_numpy(),
            saved[PROB_COLUMNS].to_numpy(),
            rtol=1e-6,
            atol=1e-8,
            err_msg=f"Фолд {i}: вероятности не совпали с сохранённым OOF",
        )
        np.testing.assert_array_equal(probabilities.idxmax(axis=1), saved["y_pred"])


def _manual_predictions(
    models: list[FoldModel | TabularPredictor], profiles: pd.DataFrame, source: Config
) -> pd.DataFrame:
    manual = pd.concat(
        [
            _predict(model, profiles.reset_index(drop=True))
            .add_prefix("prob_")
            .assign(run=source.run_name, profile_id=profiles.index, fold=i)
            for i, model in enumerate(models, 1)
        ],
        ignore_index=True,
    )[["run", "profile_id", "fold", *PROB_COLUMNS]]
    if not source.is_autogluon:
        saved = pd.read_csv(REPORT_DIR / "manual_predictions.csv")
        saved = saved.loc[saved["run"].eq(source.run_name)]
        keys = ["run", "fold", "profile_id"]
        pd.testing.assert_frame_equal(
            manual.set_index(keys, verify_integrity=True).sort_index(),
            saved.set_index(keys, verify_integrity=True).sort_index(),
            check_dtype=False,
            rtol=1e-6,
            atol=1e-8,
        )
    return manual


def _test_pass(
    models: list[FoldModel | TabularPredictor], batch: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame, float]:
    features = batch.drop(columns=TARGET)
    start = perf_counter()
    fold_probs = [_predict(model, features) for model in models]
    values = np.mean([probs.to_numpy() for probs in fold_probs], axis=0, dtype=np.float64)
    seconds = perf_counter() - start
    average = pd.DataFrame(values, index=features.index, columns=pd.Index(LABELS))
    predictions = average.add_prefix("prob_").assign(
        fold=0, split="test", y_true=batch[TARGET], y_pred=average.idxmax(axis=1)
    )[["fold", "split", "y_true", "y_pred", *PROB_COLUMNS]]
    per_fold = pd.concat(
        [probs.add_prefix("prob_").assign(fold=i) for i, probs in enumerate(fold_probs, 1)]
    )[["fold", *PROB_COLUMNS]]
    return predictions, per_fold.rename_axis("row_id").reset_index(), seconds


def _save_evaluation(
    cfg: Config,
    tracker: Tracker,
    summary: dict,
    batch: pd.DataFrame,
    oof: pd.DataFrame,
    test: pd.DataFrame,
    test_folds: pd.DataFrame,
    manual: pd.DataFrame,
    seconds: float,
) -> dict:
    metrics = {
        key: value
        for key, value in summary["metrics"].items()
        if key.startswith("val_") or key.endswith(f"_{METRIC}") or key == "train_time_sec"
    }
    metrics.update({f"test_{key}": value for key, value in classification_metrics(test).items()})
    metrics["inference_time_sec"] = seconds
    tracker.log_inputs({"test": batch}, source=DATASET)
    tracker.summary(metrics)
    run_dir = save_run(
        cfg,
        [],
        metrics,
        pd.concat([oof, test]).rename_axis("row_id").reset_index(),
        device="cpu",
        tracker_run=tracker.run_ref,
        data={**summary["data"], "evaluation_split": "fold_1_val_smoke" if cfg.smoke else "test"},
        source=summary,
        extra_predictions={"test_folds.csv": test_folds, "manual_predictions.csv": manual},
    )
    tracker.log_artifacts(run_dir)
    if tracker.backend == "mlflow":
        tracker.log_figure(plot_confusion(test, title="Матрица ошибок на test"), "confusion.html")
    return metrics


def evaluate(cfg: Config) -> dict:
    """Сохраняет итоговую оценку четырёх моделей одного исходного рана."""
    source = _source_config(cfg)
    run_dir = RUNS_DIR / cfg.run_name
    if run_dir.exists():
        raise FileExistsError(f"{run_dir} уже существует")
    for path in (CSV_PATH, CSV_PATH.parent / "splits" / f"s{cfg.seed}.json"):
        if not path.is_file():
            raise FileNotFoundError(f"Нужен локальный файл {path}")
    seed_everything(cfg.seed)
    torch.set_num_threads(THREADS)
    folds, test = load_splits(cfg.seed)
    vals = [val for _, _, val in folds]
    summary, oof = _load_oof(source, fingerprint(folds, test), vals)
    batch = vals[0] if cfg.smoke else test
    if len(batch) != 272:
        raise ValueError("Для итогового инференса ожидаются 272 строки")
    if cfg.smoke:
        print("SMOKE: вместо test оценивается внешний val первого фолда")
    profiles = _read_profiles(load_raw(), batch.columns.drop(TARGET).tolist())
    directory = Path("artifacts") / source.run_name
    models = [
        _load_autogluon(directory / f"fold_{i}")
        if cfg.is_autogluon
        else _load_model(source.run_name, i)
        for i in range(1, len(folds) + 1)
    ]
    with threadpool_limits(limits=THREADS):
        _verify_and_warm(models, vals, oof)
        manual = _manual_predictions(models, profiles, source)
        # усложнение: резервируем слепок до единственного прохода, в том числе при параллельном CLI.
        run_dir.mkdir()
        tracker = init_tracker(cfg)
        status = "FAILED"
        try:
            predictions, per_fold, seconds = _test_pass(models, batch)
            metrics = _save_evaluation(
                cfg, tracker, summary, batch, oof, predictions, per_fold, manual, seconds
            )
            status = "FINISHED"
        finally:
            tracker.finish(status)
    print(
        f"{cfg.run_name}, test {METRIC} = {metrics[f'test_{METRIC}']:.6f}, инференс {seconds:.6f} с"
    )
    return metrics
