"""Типовые графики Plotly по данным из runs/ (см. src/results.py)."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
from sklearn.metrics import confusion_matrix

from src.config import LABELS

# Jupyter сохраняет интерактивный график в outputs без запуска браузера.
pio.renderers.default = "plotly_mimetype"


def plot_curves(history: pd.DataFrame, metric: str, title: str | None = None) -> go.Figure:
    """Кривые train/val по эпохам для метрики (колонки train_<metric>, val_<metric>)."""
    fig = go.Figure()
    for split in ("train", "val"):
        col = f"{split}_{metric}"
        if col in history:
            fig.add_scatter(x=history["epoch"], y=history[col], mode="lines+markers", name=split)
    fig.update_layout(
        title=title or f"{metric} на train и val", xaxis_title="Шаг", yaxis_title=metric
    )
    return fig


def plot_confusion(
    predictions: pd.DataFrame,
    labels: list[str] | None = None,
    normalize: bool = True,
    title: str = "Матрица ошибок на val",
) -> go.Figure:
    """Матрица ошибок по строкам predictions.csv одного split (по умолчанию нормирована по строкам)."""
    cm = confusion_matrix(
        predictions["y_true"],
        predictions["y_pred"],
        labels=LABELS,
        normalize="true" if normalize else None,
    )
    names = labels or [str(i) for i in LABELS]
    fig = px.imshow(
        cm,
        x=names,
        y=names,
        text_auto=".2f" if normalize else True,
        color_continuous_scale="Blues",
        labels={
            "x": "Прогноз",
            "y": "Истинная оценка",
            "color": "Доля" if normalize else "Число вин",
        },
    )
    fig.update_layout(title=title)
    return fig


def plot_seeds(runs: pd.DataFrame, metric: str, title: str | None = None) -> go.Figure:
    """Метрика по вариантам: точка — ран (seed), ящик — разброс; runs из src.report.load_runs."""
    fig = px.box(runs, x="variant", y=metric, color="experiment", points="all", hover_data=["run"])
    fig.update_layout(
        title=title or f"{metric} по вариантам (точка — seed)",
        xaxis_title="вариант",
        yaxis_title=metric,
    )
    return fig
