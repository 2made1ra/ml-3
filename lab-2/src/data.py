"""Загрузка Wine Quality и общие разбиения для сравнения моделей."""

import hashlib
import json
from math import floor, sqrt
from pathlib import Path
from shutil import copyfile

import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.preprocessing import StandardScaler

from src.config import LABELS, N_FOLDS, Config

DATASET = "uciml/red-wine-quality-cortez-et-al-2009/versions/2"
CSV_PATH = Path("data/winequality-red.csv")
TARGET = "quality"
TEST_SEED = 42

Fold = tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]  # fit, tune, val


def load_raw() -> pd.DataFrame:
    """Возвращает исходную таблицу с индексами строк CSV до удаления повторов."""
    if not CSV_PATH.exists():
        import kagglehub

        source = Path(kagglehub.dataset_download(DATASET)) / CSV_PATH.name
        CSV_PATH.parent.mkdir(exist_ok=True)
        copyfile(source, CSV_PATH)
    return pd.read_csv(CSV_PATH)


def unique_profiles(raw: pd.DataFrame) -> pd.DataFrame:
    """Проверяет оценки и оставляет первое вхождение каждого профиля с исходным индексом."""
    features = raw.columns.drop(TARGET).tolist()
    if len(features) != 11 or not np.isfinite(raw.to_numpy()).all():
        raise ValueError("Ожидались 11 признаков и оценка без пропусков и бесконечностей")
    if set(raw[TARGET]) != set(LABELS):
        raise ValueError(f"Ожидались оценки {LABELS}")
    if raw.groupby(features)[TARGET].nunique().gt(1).any():
        raise ValueError("У одинаковых профилей разные оценки")
    return raw.drop_duplicates(features, keep="first")


def _partial_smote(cfg: Config, fit: pd.DataFrame, counts: dict[int, int]) -> pd.DataFrame:
    targets = {
        c: min(cfg.smote_max_multiplier * counts[c], floor(sqrt(counts[c] * counts[5]) + 0.5))
        for c in (3, 4, 7, 8)
    }
    # усложнение: для поиска соседей выравниваем шкалы признаков только внутри fit.
    features = fit.drop(columns=TARGET)
    scaler = StandardScaler()
    scaled = scaler.fit_transform(features.to_numpy())
    smote = SMOTE(
        sampling_strategy=targets, k_neighbors=cfg.smote_k_neighbors, random_state=cfg.seed
    )
    x, y = smote.fit_resample(scaled, fit[TARGET].to_numpy())
    # Исходные измерения сохраняем точно, отрицательные индексы отличают новые строки от CSV.
    synthetic = pd.DataFrame(
        scaler.inverse_transform(x[len(fit) :]),
        columns=features.columns,
        index=pd.RangeIndex(len(fit) - len(y), 0),
    )
    synthetic[TARGET] = y[len(fit) :]
    return pd.concat([fit, synthetic])


def prepare_fit(cfg: Config, fit: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series | None, dict]:
    """Возвращает обучающую выборку, веса строк и статистику балансировки текущего фолда."""
    if cfg.variant == "catboost":
        return fit, None, {}

    counts = fit[TARGET].value_counts().sort_index()
    if cfg.variant == "catboost-weights":
        # усложнение: меняем вклад классов только в fit, сохраняя средний вес строки равным 1.
        weights = counts.astype(float).pow(-cfg.weight_power)
        weights /= (counts * weights).sum() / len(fit)
        return (
            fit,
            fit[TARGET].map(weights),
            {"counts": counts.to_dict(), "weights": weights.to_dict()},
        )
    if cfg.variant == "catboost-smote":
        combined = _partial_smote(cfg, fit, counts.to_dict())
        return (
            combined,
            None,
            {
                "counts": counts.to_dict(),
                "resampled_counts": combined[TARGET].value_counts().sort_index().to_dict(),
            },
        )
    raise ValueError(f"Неизвестный вариант CatBoost: {cfg.variant}")


def _index_hash(part: pd.DataFrame) -> str:
    return hashlib.sha256(json.dumps(part.index.tolist()).encode()).hexdigest()


def fingerprint(folds: list[Fold], test: pd.DataFrame) -> dict:
    """Возвращает источник, SHA-256 файла и хеши индексов в порядке строк каждой выборки."""
    return {
        "source": DATASET,
        "csv_sha256": hashlib.sha256(CSV_PATH.read_bytes()).hexdigest(),
        "test_sha256": _index_hash(test),
        "folds": [
            {
                "fold": i,
                "fit_sha256": _index_hash(fit),
                "tune_sha256": _index_hash(tune),
                "val_sha256": _index_hash(val),
            }
            for i, (fit, tune, val) in enumerate(folds, 1)
        ],
    }


def _save_splits(seed: int, folds: list[Fold], test: pd.DataFrame) -> None:
    path = CSV_PATH.parent / "splits" / f"s{seed}.json"
    manifest = {
        "seed": seed,
        "test_seed": TEST_SEED,
        "test": test.index.tolist(),
        "folds": [
            {
                "fold": i,
                "fit": fit.index.tolist(),
                "tune": tune.index.tolist(),
                "val": val.index.tolist(),
            }
            for i, (fit, tune, val) in enumerate(folds, 1)
        ],
        "fingerprint": fingerprint(folds, test),
    }
    if path.exists():
        if json.loads(path.read_text()) != manifest:
            raise ValueError(f"Индексы или хеши не совпадают с сохранённым разбиением {path}")
        return
    path.parent.mkdir(exist_ok=True)
    with path.open("x") as file:
        json.dump(manifest, file, indent=2)
        file.write("\n")


def load_splits(seed: int) -> tuple[list[Fold], pd.DataFrame]:
    """Возвращает фолды (fit, tune, val) и фиксированный test, сохраняет или сверяет индексы."""
    profiles = unique_profiles(load_raw())
    pool, test = train_test_split(
        profiles, test_size=0.2, random_state=TEST_SEED, stratify=profiles[TARGET]
    )
    cv = StratifiedKFold(n_splits=N_FOLDS, shuffle=True, random_state=seed)
    folds = []
    for train_idx, val_idx in cv.split(pool, pool[TARGET]):
        train, val = pool.iloc[train_idx], pool.iloc[val_idx]
        # усложнение: отдельная tune нужна, чтобы подбор и early stopping не видели внешний val.
        fit, tune = train_test_split(
            train, test_size=0.2, random_state=seed, stratify=train[TARGET]
        )
        parts = [fit, tune, val, test]
        if any(set(part[TARGET]) != set(LABELS) for part in parts):
            raise ValueError("В одной из выборок отсутствуют классы")
        if not pd.concat(parts).index.sort_values().equals(profiles.index.sort_values()):
            raise ValueError("В разбиении есть пропуски или повторения строк")
        folds.append((fit, tune, val))
    val_index = pd.concat([val for _, _, val in folds]).index
    if not val_index.sort_values().equals(pool.index.sort_values()):
        raise ValueError("Каждый профиль вне test должен встретиться в val ровно один раз")
    _save_splits(seed, folds, test)
    return folds, test
