"""Обучение и итоговая оценка CatBoost, LightAutoML и AutoGluon."""

from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
from catboost import CatBoostClassifier

from src.config import AUTOGLUON_BUDGETS, LABELS, METRIC, N_FOLDS, Config, parse_cli
from src.data import DATASET, TARGET, Fold, fingerprint, load_splits, prepare_fit
from src.plots import plot_confusion
from src.report import classification_metrics
from src.results import check_new_run, save_run
from src.tracking import Tracker, init_tracker
from src.utils import seed_everything


def _check_variant(cfg: Config) -> None:
    if (cfg.experiment, cfg.variant, cfg.reference) not in {
        ("base", "catboost", ""),
        ("base", "lightautoml", ""),
        ("base", "autogluon", ""),
        ("h1", "catboost-weights", "base/catboost"),
        ("h2", "catboost-smote", "base/catboost"),
        ("h3", "lightautoml-budget", "base/lightautoml"),
        ("h4", "lightautoml-no-tuned", "base/lightautoml"),
        ("h5", "autogluon", "base/autogluon"),
        ("h6", "autogluon", "base/autogluon"),
    }:
        raise ValueError("Сочетание --exp, --variant и --ref не соответствует плану эксперимента")
    if cfg.is_autogluon:
        full_budget, smoke_budget = AUTOGLUON_BUDGETS[cfg.experiment]
        budget = smoke_budget if cfg.smoke else full_budget
        ensemble = cfg.experiment != "h6"
        if (cfg.budget_sec, cfg.fit_weighted_ensemble) != (budget, ensemble):
            raise ValueError(
                f"Для {cfg.experiment}/autogluon нужны budget_sec={budget} "
                f"и fit_weighted_ensemble={str(ensemble).lower()}"
            )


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
    directory = Path("artifacts") / run_name
    if (directory / "fold_1.joblib").is_file():
        from src.lightautoml import predict_ensemble as predict_lightautoml

        return predict_lightautoml(run_name, features)
    if (directory / "fold_1" / "predictor.pkl").is_file():
        from src.autogluon import predict_ensemble as predict_autogluon

        return predict_autogluon(run_name, features)

    probabilities = []
    for i in range(1, N_FOLDS + 1):
        model = CatBoostClassifier()
        model.load_model(str(directory / f"fold_{i}.cbm"))
        probabilities.append(_probabilities(model, features).to_numpy())
    return pd.DataFrame(
        np.mean(probabilities, axis=0), index=features.index, columns=pd.Index(LABELS)
    )


def _predict_val(probs: pd.DataFrame, val: pd.DataFrame, fold: int) -> pd.DataFrame:
    predictions = pd.DataFrame(
        {"fold": fold, "split": "val", "y_true": val[TARGET], "y_pred": probs.idxmax(axis=1)}
    )
    return predictions.join(probs.add_prefix("prob_"))


def _catboost_fold(cfg: Config, fold: Fold, path: Path, curves: dict, metrics: dict):
    fit, tune, val = fold
    model, elapsed, preparation_time, metadata = _fit(cfg, fit, tune)
    if metadata:
        metrics["preparation_time_sec"] = (
            metrics.get("preparation_time_sec", 0.0) + preparation_time
        )
    # усложнение: сохраняем все четыре модели, чтобы усреднять вероятности для новых объектов.
    model.save_model(str(path))
    metrics[f"{path.stem}_tree_count"] = model.tree_count_
    losses = model.get_evals_result()
    curves[f"{path.stem}_fit_loss"] = pd.Series(losses["learn"][cfg.loss_function])
    curves[f"{path.stem}_tune_loss"] = pd.Series(losses["validation"][cfg.eval_metric])
    return _probabilities(model, val.drop(columns=TARGET)), elapsed, metadata


def _cross_validate(cfg: Config, folds: list[Fold], directory: Path, tracker: Tracker):
    predictions = []
    curves = {}
    steps = []
    details = []
    metrics = {"train_time_sec": 0.0}
    for i, fold in enumerate(folds, 1):
        fit, tune, val = fold
        name = f"fold_{i}"
        if cfg.is_lightautoml or cfg.is_autogluon:
            if cfg.is_autogluon:
                from src.autogluon import fit_fold as fit_autogluon_fold

                probs, stats, metadata = fit_autogluon_fold(cfg, fit, tune, val, directory / name)
            else:
                from src.lightautoml import fit_fold as fit_lightautoml_fold

                probs, stats, metadata = fit_lightautoml_fold(
                    cfg, fit, tune, val, directory / f"{name}.joblib"
                )
            elapsed = stats["train_time_sec"]
            metrics["prediction_time_sec"] = (
                metrics.get("prediction_time_sec", 0.0) + stats["prediction_time_sec"]
            )
            steps.append(stats)
        else:
            probs, elapsed, metadata = _catboost_fold(
                cfg, fold, directory / f"{name}.cbm", curves, metrics
            )
        if metadata:
            details.append({"fold": i, **metadata})
        pred = _predict_val(probs, val, i)
        predictions.append(pred)
        metrics["train_time_sec"] += elapsed
        score = classification_metrics(pred)[METRIC]
        metrics[f"{name}_{METRIC}"] = score
        if steps:
            steps[-1][f"val_{METRIC}"] = score
        tracker.log_inputs(
            {f"{name}_fit": fit, f"{name}_tune": tune, f"{name}_val": val}, source=DATASET
        )
        print(f"Фолд {i} из {N_FOLDS}, {METRIC} = {score:.4f}, обучение {elapsed:.3f} с")

    oof = pd.concat(predictions, verify_integrity=True).sort_index()
    expected = pd.concat(folds[0])[TARGET].sort_index()
    if not oof["y_true"].equals(expected):
        raise ValueError("OOF-прогнозы должны покрывать все профили вне test ровно один раз")
    metrics.update({f"val_{key}": value for key, value in classification_metrics(oof).items()})
    # усложнение: у AutoML шаг epoch соответствует фолду для общего импорта в MLflow.
    history = pd.DataFrame(steps or curves)
    history.index += 1
    for epoch, (_, row) in enumerate(history.iterrows(), 1):
        tracker.log(row.dropna().to_dict(), step=epoch)
    return (
        history.rename_axis("epoch").reset_index(),
        metrics,
        oof.rename_axis("row_id").reset_index(),
        details,
    )


def train(cfg: Config) -> dict:
    """Запускает обучение с OOF-прогнозом или итоговую оценку сохранённых моделей."""
    check_new_run(cfg.run_name)
    if cfg.is_final:
        from src.final import evaluate

        return evaluate(cfg)
    _check_variant(cfg)
    seed_everything(cfg.seed)
    folds, test = load_splits(cfg.seed)
    directory = Path("artifacts") / cfg.run_name
    directory.mkdir(parents=True, exist_ok=cfg.smoke)
    tracker = init_tracker(cfg)
    status = "FAILED"
    try:
        history, metrics, predictions, details = _cross_validate(cfg, folds, directory, tracker)
        data = fingerprint(folds, test)
        if details and not cfg.is_lightautoml and not cfg.is_autogluon:
            data["balancing"] = details
        tracker.summary(metrics)
        run_dir = save_run(
            cfg,
            history.to_dict("records"),
            metrics,
            predictions,
            device="cpu",
            tracker_run=tracker.run_ref,
            data=data,
            lightautoml=details if cfg.is_lightautoml else None,
            autogluon=details if cfg.is_autogluon else None,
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
    """Замеряет обучение на первом фолде за K деревьев CatBoost или K секунд AutoML."""
    _check_variant(cfg)
    if steps < 1:
        raise ValueError("Для замера укажите положительное целое число")
    seed_everything(cfg.seed)
    folds, _ = load_splits(cfg.seed)
    fit, tune, _ = folds[0]
    if cfg.is_lightautoml:
        from src.lightautoml import benchmark as benchmark_lightautoml

        benchmark_lightautoml(cfg, fit, tune, steps)
        return
    if cfg.is_autogluon:
        from src.autogluon import benchmark as benchmark_autogluon

        benchmark_autogluon(cfg, fit, tune, steps)
        return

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
