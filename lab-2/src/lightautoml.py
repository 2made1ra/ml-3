"""Обучение табличного пресета LightAutoML и прогноз по моделям фолдов."""

import logging
from collections import Counter
from io import StringIO
from pathlib import Path
from time import perf_counter
from typing import cast

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, log_loss

from src.config import LABELS, LAMA_READER_JOBS, N_FOLDS, Config
from src.data import TARGET
from src.utils import seed_everything

# isort: split
# усложнение: на Mac загружаем torch через src.utils до LightGBM для доступа к libomp.
from lightautoml.automl.blend import WeightedBlender
from lightautoml.automl.presets.tabular_presets import TabularAutoML
from lightautoml.ml_algo.base import MLAlgo
from lightautoml.ml_algo.tuning.optuna import OptunaTuner
from lightautoml.reader.base import PandasToPandasReader
from lightautoml.tasks import Task


# усложнение: после отбора LightAutoML удаляет модели с нулевым весом из списка обученных.
class _Blender(WeightedBlender):
    def fit_predict(self, predictions, pipes, class_mapping):
        """Запоминает состав моделей перед подбором весов."""
        self.trained = [algo.name for pipe in pipes for algo in pipe.ml_algos]
        return super().fit_predict(predictions, pipes, class_mapping)


class _Preset(TabularAutoML):
    general_params: dict
    blender: _Blender
    reader: PandasToPandasReader

    @property
    def class_mapping(self) -> dict[int, int]:
        """Возвращает внутренние коды оценок данного фолда."""
        mapping = cast(dict, self.reader.class_mapping)
        return {int(c): int(i) for c, i in mapping.items()}

    def create_automl(self, **fit_args) -> None:
        """Сохраняет имена кандидатов и доступ к исследованиям до удаления моделей."""
        super().create_automl(**fit_args)
        self.blender = _Blender(
            max_nonzero_coef=self.general_params["weighted_blender_max_nonzero_coef"]
        )
        self.candidates = []
        self.tuners = {}
        for pipe in self._levels[0]:
            for algo, tuner in zip(pipe._ml_algos, pipe.params_tuners, strict=True):
                name = cast(MLAlgo, algo).name
                self.candidates.append(name)
                if isinstance(tuner, OptunaTuner):
                    key = "lgb" if name.endswith("LightGBM") else "cb"
                    self.tuners[key] = tuner


def _fit(cfg: Config, fit: pd.DataFrame, tune: pd.DataFrame, seconds: int):
    seed_everything(cfg.seed)
    model = _Preset(
        task=Task("multiclass", loss=cfg.loss_function, metric=cfg.eval_metric),
        timeout=seconds,
        cpu_limit=cfg.thread_count,
        gpu_ids="",
        reader_params={"random_state": cfg.seed, "n_jobs": LAMA_READER_JOBS},
        general_params={"use_algos": cfg.use_algos},
    )
    train = fit.reset_index(drop=True)
    valid = tune.reset_index(drop=True)
    # усложнение: LightAutoML продолжает поиск после ошибок кандидатов и пишет причину в лог.
    errors = StringIO()
    handler = logging.StreamHandler(errors)
    handler.setLevel("INFO2")
    logger = logging.getLogger("lightautoml.ml_algo.utils")
    logger.addHandler(handler)
    try:
        start = perf_counter()
        result = model.fit_predict(train, roles={"target": TARGET}, valid_data=valid)
        elapsed = perf_counter() - start
    finally:
        logger.removeHandler(handler)
    return model, result.data, elapsed, errors.getvalue().strip()


def _probabilities(model: _Preset, values: np.ndarray, index: pd.Index) -> pd.DataFrame:
    # усложнение: внутренние коды классов зависят от частот в fit каждого фолда.
    mapping = model.class_mapping
    order = [mapping[c] for c in LABELS]
    probs = values[:, order]
    if not (
        np.isfinite(probs).all()
        and (probs >= 0).all()
        and (probs <= 1).all()
        and np.allclose(probs.sum(axis=1), 1)
    ):
        raise ValueError("LightAutoML вернул некорректные вероятности классов")
    return pd.DataFrame(probs, index=index, columns=pd.Index(LABELS))


def _metadata(model: _Preset, errors: str) -> dict:
    trials: dict[str, dict] = {key: {"COMPLETE": 0, "FAIL": 0} for key in ("lgb", "cb")}
    for key, tuner in model.tuners.items():
        if tuner.study is None:
            continue
        states = Counter(t.state.name for t in tuner.study.trials)
        trials[key] = {
            "COMPLETE": states["COMPLETE"],
            "FAIL": states["FAIL"],
            "timeout_sec": tuner.timeout,
            "max_trials": tuner.n_trials,
        }
    del model.tuners
    trained = model.blender.trained
    ensemble = dict(zip(model.collect_model_stats(), map(float, model.blender.wts), strict=True))
    missing = [name for name in model.candidates if name not in trained]
    return {
        "class_mapping": model.class_mapping,
        "roles": {name: role.name for name, role in model.reader.roles.items()},
        "candidates": model.candidates,
        "trained": trained,
        "skipped": [name for name in missing if name not in errors],
        "failed": [name for name in missing if name in errors],
        "errors": errors,
        "trials": trials,
        "ensemble": ensemble,
    }


def fit_fold(
    cfg: Config, fit: pd.DataFrame, tune: pd.DataFrame, val: pd.DataFrame, path: Path
) -> tuple[pd.DataFrame, dict, dict]:
    """Сохраняет модель фолда и возвращает вероятности val, метрики и состав поиска."""
    model, values, elapsed, errors = _fit(cfg, fit, tune, cast(int, cfg.budget_sec))
    tune_probs = _probabilities(model, values, tune.index)
    features = val.drop(columns=TARGET).reset_index(drop=True)
    model.predict(fit.drop(columns=TARGET).head(1).reset_index(drop=True))
    start = perf_counter()
    result = model.predict(features)
    prediction_time = perf_counter() - start
    probs = _probabilities(model, result.data, val.index)
    details = _metadata(model, errors)
    stats = {
        "train_time_sec": elapsed,
        "prediction_time_sec": prediction_time,
        "tune_log_loss": log_loss(tune[TARGET], tune_probs, labels=LABELS),
        "tune_f1_macro": f1_score(
            tune[TARGET], tune_probs.idxmax(axis=1), labels=LABELS, average="macro", zero_division=0
        ),
        "lgb_trials": details["trials"]["lgb"]["COMPLETE"],
        "cb_trials": details["trials"]["cb"]["COMPLETE"],
        "model_count": len(details["trained"]),
        "ensemble_size": len(details["ensemble"]),
    }
    # усложнение: сохраняем весь pipeline фолда для прогноза по исходным признакам новых вин.
    joblib.dump(model, path)
    return probs, stats, details


def predict_ensemble(run_name: str, features: pd.DataFrame) -> pd.DataFrame:
    """Усредняет вероятности оценок 3–8 по сохранённым моделям фолдов."""
    directory = Path("artifacts") / run_name
    data = features.reset_index(drop=True)
    predictions = []
    for i in range(1, N_FOLDS + 1):
        model = joblib.load(directory / f"fold_{i}.joblib")
        probs = _probabilities(model, model.predict(data).data, features.index)
        predictions.append(probs.to_numpy())
    return pd.DataFrame(
        np.mean(predictions, axis=0), index=features.index, columns=pd.Index(LABELS)
    )


def benchmark(cfg: Config, fit: pd.DataFrame, tune: pd.DataFrame, seconds: int) -> None:
    """Измеряет время поиска на первом фолде при заданном лимите в секундах."""
    _, _, elapsed, _ = _fit(cfg, fit, tune, seconds)
    print(f"Лимит на первый фолд {seconds} с, обучение заняло {elapsed:.3f} с")
    print(f"Сумма лимитов на {N_FOLDS} фолда — {cast(int, cfg.budget_sec) * N_FOLDS} с")
