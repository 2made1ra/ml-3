"""Обучение CatBoost с исходными частотами, весами или частичным SMOTE."""

from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
from catboost import CatBoostClassifier

from src.config import LABELS, METRIC, N_FOLDS, Config, parse_cli
from src.data import DATASET, TARGET, Fold, fingerprint, load_splits, prepare_fit
from src.plots import plot_confusion
from src.report import classification_metrics
from src.results import check_new_run, save_run
from src.tracking import Tracker, init_tracker
from src.utils import seed_everything


def _check_variant(cfg: Config) -> None:
    if (cfg.experiment, cfg.variant, cfg.reference) not in {
        ("base", "catboost", ""),
        ("h1", "catboost-weights", "base/catboost"),
        ("h2", "catboost-smote", "base/catboost"),
    }:
        raise ValueError("Сочетание --exp, --variant и --ref не соответствует плану эксперимента")


def _fit(cfg: Config, fit: pd.DataFrame, tune: pd.DataFrame, steps: int | None = None):
    start = perf_counter()
    prepared, weights, metadata = prepare_fit(cfg, fit)
    preparation_time = perf_counter() - start
    model = CatBoostClassifier(
        iterations=cfg.iterations if steps is None else steps,
        depth=cfg.depth,
        learning_rate=cfg.learning_rate,
        l2_leaf_reg=cfg.l2_leaf_reg,
        loss_function=cfg.loss_function,
        eval_metric=cfg.eval_metric,
        random_seed=cfg.seed,
        thread_count=cfg.thread_count,
        task_type="CPU",
        allow_writing_files=False,
        verbose=False,
    )
    x, y = prepared.drop(columns=TARGET), prepared[TARGET]
    eval_set = tune.drop(columns=TARGET), tune[TARGET]
    start = perf_counter()
    model.fit(
        x,
        y,
        # усложнение: в H1 взвешиваем только fit, чтобы критерий остановки на tune остался общим.
        sample_weight=weights,
        eval_set=eval_set,
        early_stopping_rounds=cfg.early_stopping_rounds if steps is None else None,
        use_best_model=cfg.use_best_model and steps is None,
    )
    return model, perf_counter() - start, preparation_time, metadata


def _probabilities(model: CatBoostClassifier, features: pd.DataFrame) -> pd.DataFrame:
    values = model.predict_proba(features, thread_count=model.get_param("thread_count"))
    return pd.DataFrame(values, index=features.index, columns=model.classes_)[LABELS]


def predict_ensemble(run_name: str, features: pd.DataFrame) -> pd.DataFrame:
    """Возвращает средние вероятности классов 3–8 по сохранённым моделям фолдов."""
    probabilities = []
    for i in range(1, N_FOLDS + 1):
        model = CatBoostClassifier()
        model.load_model(str(Path("artifacts") / run_name / f"fold_{i}.cbm"))
        probabilities.append(_probabilities(model, features).to_numpy())
    return pd.DataFrame(
        np.mean(probabilities, axis=0), index=features.index, columns=pd.Index(LABELS)
    )


def _predict_val(model: CatBoostClassifier, val: pd.DataFrame, fold: int) -> pd.DataFrame:
    probs = _probabilities(model, val.drop(columns=TARGET))
    predictions = pd.DataFrame(
        {"fold": fold, "split": "val", "y_true": val[TARGET], "y_pred": probs.idxmax(axis=1)}
    )
    return predictions.join(probs.add_prefix("prob_"))


def _cross_validate(cfg: Config, folds: list[Fold], directory: Path, tracker: Tracker):
    predictions = []
    curves = {}
    balancing = []
    metrics = {"train_time_sec": 0.0}
    for i, (fit, tune, val) in enumerate(folds, 1):
        name = f"fold_{i}"
        model, elapsed, preparation_time, metadata = _fit(cfg, fit, tune)
        if metadata:
            balancing.append({"fold": i, **metadata})
            metrics["preparation_time_sec"] = (
                metrics.get("preparation_time_sec", 0.0) + preparation_time
            )
        # усложнение: сохраняем все четыре модели, чтобы усреднять вероятности для новых объектов.
        model.save_model(str(directory / f"{name}.cbm"))
        pred = _predict_val(model, val, i)
        predictions.append(pred)
        metrics["train_time_sec"] += elapsed
        metrics[f"{name}_tree_count"] = model.tree_count_
        metrics[f"{name}_{METRIC}"] = classification_metrics(pred)[METRIC]
        losses = model.get_evals_result()
        curves[f"{name}_fit_loss"] = pd.Series(losses["learn"][cfg.loss_function])
        curves[f"{name}_tune_loss"] = pd.Series(losses["validation"][cfg.eval_metric])
        tracker.log_inputs(
            {f"{name}_fit": fit, f"{name}_tune": tune, f"{name}_val": val}, source=DATASET
        )
        print(f"Фолд {i} из {N_FOLDS}, деревьев {model.tree_count_}, обучение {elapsed:.3f} с")

    oof = pd.concat(predictions, verify_integrity=True).sort_index()
    expected = pd.concat(folds[0])[TARGET].sort_index()
    if not oof["y_true"].equals(expected):
        raise ValueError("OOF-прогнозы должны покрывать все профили вне test ровно один раз")
    metrics.update({f"val_{key}": value for key, value in classification_metrics(oof).items()})
    history = pd.DataFrame(curves)
    history.index += 1
    for epoch, (_, row) in enumerate(history.iterrows(), 1):
        tracker.log(row.dropna().to_dict(), step=epoch)
    return (
        history.rename_axis("epoch").reset_index(),
        metrics,
        oof.rename_axis("row_id").reset_index(),
        balancing,
    )


def train(cfg: Config) -> dict:
    """Обучает CatBoost на всех фолдах и сохраняет модели, историю и OOF-прогнозы."""
    check_new_run(cfg.run_name)
    _check_variant(cfg)
    seed_everything(cfg.seed)
    folds, test = load_splits(cfg.seed)
    directory = Path("artifacts") / cfg.run_name
    directory.mkdir(parents=True, exist_ok=cfg.smoke)
    tracker = init_tracker(cfg)
    status = "FAILED"
    try:
        history, metrics, predictions, balancing = _cross_validate(cfg, folds, directory, tracker)
        data = fingerprint(folds, test)
        if balancing:
            data["balancing"] = balancing
        tracker.summary(metrics)
        run_dir = save_run(
            cfg,
            history.to_dict("records"),
            metrics,
            predictions,
            device="cpu",
            tracker_run=tracker.run_ref,
            data=data,
        )
        tracker.log_artifacts(run_dir)
        if tracker.backend == "mlflow":
            tracker.log_figure(plot_confusion(predictions), "confusion.html")
        print(f"{cfg.run_name}, OOF {METRIC} = {metrics[f'val_{METRIC}']:.6f}")
        status = "FINISHED"
        return metrics
    finally:
        tracker.finish(status)


def benchmark(cfg: Config, steps: int) -> None:
    """Замеряет время заданного числа деревьев на первом фолде без ранней остановки."""
    _check_variant(cfg)
    if steps < 1:
        raise ValueError("Для замера нужно хотя бы одно дерево")
    seed_everything(cfg.seed)
    folds, _ = load_splits(cfg.seed)
    fit, tune, _ = folds[0]
    model, elapsed, preparation_time, metadata = _fit(cfg, fit, tune, steps)
    if model.tree_count_ != steps:
        raise ValueError("Число обученных деревьев не совпало с заданным")
    per_tree = elapsed / steps
    estimate = per_tree * cfg.iterations * N_FOLDS
    if metadata:
        print(f"Подготовка fit первого фолда заняла {preparation_time:.3f} с")
    print(f"Деревьев {steps}, обучение {elapsed:.3f} с, {per_tree:.6f} с на дерево")
    print(f"Оценка для {N_FOLDS} фолдов по {cfg.iterations} деревьев — {estimate:.2f} с")


if __name__ == "__main__":
    configs, steps = parse_cli()
    if steps is not None:
        benchmark(configs[0], steps)
    else:
        for cfg in configs:
            train(cfg)
