"""Обучение AutoGluon Tabular и прогноз по моделям фолдов."""

import logging
import re
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from typing import cast

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, log_loss

from src.config import LABELS, N_FOLDS, Config
from src.data import TARGET
from src.utils import seed_everything

# isort: split
# усложнение: на Mac загружаем torch через src.utils до LightGBM для доступа к libomp.
from autogluon.features.generators import AutoMLPipelineFeatureGenerator
from autogluon.tabular import TabularPredictor


def _fit(cfg: Config, fit: pd.DataFrame, tune: pd.DataFrame, path: Path, seconds: int):
    seed_everything(cfg.seed)
    model = TabularPredictor(
        label=TARGET,
        problem_type="multiclass",
        eval_metric=cfg.eval_metric,
        path=str(path),
        learner_kwargs=cfg.autogluon_learner_kwargs,
    )
    # усложнение: при исчерпании лимита AutoGluon сообщает о пропусках только в журнале.
    messages = StringIO()
    handler = logging.StreamHandler(messages)
    logger = logging.getLogger("autogluon.tabular.trainer.abstract_trainer")
    level = logger.level
    logger.setLevel(15)
    logger.addHandler(handler)
    try:
        start = perf_counter()
        # усложнение: без предварительного fit генератор AutoGluon обучается на fit и tune вместе.
        generator = AutoMLPipelineFeatureGenerator()
        generator.fit(fit.drop(columns=TARGET))
        model.fit(
            train_data=fit,
            tuning_data=tune,
            time_limit=seconds,
            feature_generator=generator,
            **cfg.autogluon_fit_params,
        )
        elapsed = perf_counter() - start
    finally:
        logger.removeHandler(handler)
        logger.setLevel(level)
    _verify_cached_split(model, "train", fit)
    _verify_cached_split(model, "val", tune)
    return model, elapsed, messages.getvalue()


def _verify_cached_split(model: TabularPredictor, split: str, original: pd.DataFrame) -> None:
    x, y = model.load_data_internal(data=split)
    # усложнение: AutoGluon 1.6.1 оставляет пустой столбец весов при отключённых весах.
    if None in x.columns and x[None].isna().all():
        x = x.drop(columns=[None])
    expected_y = cast(pd.Series, model.transform_labels(original[TARGET]))
    pd.testing.assert_frame_equal(x, original.drop(columns=TARGET), check_exact=True)
    pd.testing.assert_series_equal(y, expected_y, check_exact=True)


def _probabilities(model: TabularPredictor, result: pd.DataFrame, index: pd.Index) -> pd.DataFrame:
    if (
        list(result.columns) != list(model.class_labels)
        or set(result.columns) != set(LABELS)
        or not result.index.equals(index)
    ):
        raise ValueError("Столбцы классов или индексы прогноза AutoGluon не совпали с ожидаемыми")
    probs = result[LABELS].set_axis(index)
    values = probs.to_numpy()
    if not (
        np.isfinite(values).all()
        and (values >= 0).all()
        and (values <= 1).all()
        and np.allclose(values.sum(axis=1), 1)
    ):
        raise ValueError("AutoGluon вернул некорректные вероятности классов")
    return probs


def _search_outcomes(model: TabularPredictor, messages: str) -> tuple[list[dict], list[dict]]:
    failures = model.model_failures().reindex(columns=["model", "exc_type", "total_time"])
    failed = []
    skipped = []
    for record in failures.to_dict("records"):
        if record["exc_type"] in {"TimeLimitExceeded", "InsufficientTime"}:
            skipped.append(record)
        else:
            failed.append(record)
    for name, reason in re.findall(
        r"^\s*Skipping ([\w-]+) (due to lack of time remaining\.|because a fit constraint is not satisfied:)",
        messages,
        flags=re.MULTILINE,
    ):
        kind = "InsufficientTime" if reason.startswith("due to") else "ConstraintViolationError"
        skipped.append({"model": name, "exc_type": kind, "total_time": None})
    return failed, skipped


def _metadata(model: TabularPredictor, messages: str) -> dict:
    names = model.model_names()
    features = {}
    ensemble = {}
    for name in names:
        info = model.model_info(name)
        if info["model_type"] == "WeightedEnsembleModel":
            for child in info["children_info"].values():
                ensemble.update(
                    {key: float(value) for key, value in child["model_weights"].items()}
                )
        else:
            features[name] = info["features"]
    failed, skipped = _search_outcomes(model, messages)
    leaderboard = model.leaderboard()
    return {
        "class_labels": list(map(int, model.class_labels)),
        "feature_metadata_in": model.feature_metadata_in.to_dict(),
        "feature_metadata": model.feature_metadata.to_dict(),
        "model_features": features,
        "trained": names,
        "leaderboard": leaderboard.astype(object)
        .where(leaderboard.notna(), None)
        .to_dict("records"),
        "best_model": model.model_best,
        "ensemble": ensemble,
        "failed": failed,
        "skipped": skipped,
    }


def fit_fold(
    cfg: Config, fit: pd.DataFrame, tune: pd.DataFrame, val: pd.DataFrame, path: Path
) -> tuple[pd.DataFrame, dict, dict]:
    """Сохраняет модели фолда и возвращает вероятности val, метрики и состав поиска."""
    model, elapsed, messages = _fit(cfg, fit, tune, path, cast(int, cfg.budget_sec))
    # усложнение: без загрузки ансамбля в память predict_proba читает модели с диска.
    model.persist(models="best", with_ancestors=True, max_memory=None)
    model.predict_proba(fit.drop(columns=TARGET).head(1))
    features = val.drop(columns=TARGET)
    start = perf_counter()
    result = cast(pd.DataFrame, model.predict_proba(features))
    prediction_time = perf_counter() - start
    probs = _probabilities(model, result, val.index)
    tune_result = cast(pd.DataFrame, model.predict_proba(tune.drop(columns=TARGET)))
    tune_probs = _probabilities(model, tune_result, tune.index)
    details = _metadata(model, messages)
    stats = {
        "train_time_sec": elapsed,
        "prediction_time_sec": prediction_time,
        "tune_log_loss": log_loss(tune[TARGET], tune_probs, labels=LABELS),
        "tune_f1_macro": f1_score(
            tune[TARGET], tune_probs.idxmax(axis=1), labels=LABELS, average="macro", zero_division=0
        ),
        "model_count": len(details["trained"]),
        "ensemble_size": len(details["ensemble"]),
    }
    return probs, stats, details


def predict_ensemble(run_name: str, features: pd.DataFrame) -> pd.DataFrame:
    """Усредняет вероятности оценок 3–8 по сохранённым моделям фолдов."""
    directory = Path("artifacts") / run_name
    predictions = []
    for i in range(1, N_FOLDS + 1):
        model = TabularPredictor.load(str(directory / f"fold_{i}"))
        result = cast(pd.DataFrame, model.predict_proba(features))
        predictions.append(_probabilities(model, result, features.index).to_numpy())
    return pd.DataFrame(
        np.mean(predictions, axis=0), index=features.index, columns=pd.Index(LABELS)
    )


def benchmark(cfg: Config, fit: pd.DataFrame, tune: pd.DataFrame, seconds: int) -> None:
    """Измеряет время поиска на первом фолде при заданном лимите в секундах."""
    with TemporaryDirectory() as directory:
        _, elapsed, _ = _fit(cfg, fit, tune, Path(directory), seconds)
    print(f"Лимит на первый фолд {seconds} с, обучение заняло {elapsed:.3f} с")
    print(f"Сумма лимитов на {N_FOLDS} фолда — {cast(int, cfg.budget_sec) * N_FOLDS} с")
