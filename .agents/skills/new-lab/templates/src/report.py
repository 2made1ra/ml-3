"""Таблицы экспериментов из runs/: среднее ± std по seeds, Δ к референсу ± SE и вердикт по шуму.

Запуск из папки лабы после ранов:
    uv run python -m src.report
Перезаписывает сгенерированное, руками его не правят:
- reports/results.md — все эксперименты;
- reports/experiments/*.md — таблица между строками `<!-- report:<эксперимент> -->` и `<!-- /report -->`.

Вердикт по val_<METRIC> (src/config.py): Δ = вариант − референс; парно по общим seeds, если их
≥ 2 (общий шум разбиения и инициализации вычитается), иначе по средним. |Δ| > 2·SE в лучшую
сторону — «лучше», в худшую — «хуже», иначе «в пределах шума». У final Δ считается по
test_<METRIC>: это отчёт о финальных моделях, решения по нему не принимаются.
У эксперимента без референса (base) вместо Δ — MDE ≈ 2·σ·√(2/n): минимальный различимый Δ.
"""

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import MAXIMIZE, METRIC
from src.results import RUNS_DIR

REPORTS_DIR = Path("reports")
BLOCK = re.compile(r"(<!-- report:(\S+) -->\n).*?(<!-- /report -->)", re.DOTALL)


def load_runs() -> pd.DataFrame:
    """Раны из runs/ без smoke, по строке на ран: эксперимент, вариант, seed, коммит и метрики."""
    rows = []
    for path in RUNS_DIR.glob("*/summary.json"):
        summary = json.loads(path.read_text())
        cfg = summary["config"]
        if cfg["smoke"]:
            continue
        rows.append(
            {
                "run": summary["run_name"],
                "experiment": cfg["experiment"],
                "variant": cfg["variant"],
                "reference": cfg["reference"],
                "seed": cfg["seed"],
                "finished_at": summary["finished_at"],
                "commit": summary["git_commit"][:7] + ("-dirty" if summary["git_dirty"] else ""),
                **summary["metrics"],
            }
        )
    if not rows:
        return pd.DataFrame({"run": [], "experiment": [], "variant": [], "reference": []})
    return pd.DataFrame(rows).sort_values(["finished_at", "run"], ignore_index=True)


def _delta(var: pd.Series, ref: pd.Series) -> tuple[float, float]:
    """Δ = вариант − референс и SE разности; значения индексированы по seed."""
    common = var.index.intersection(ref.index)
    if len(common) >= 2:
        diff = var[common] - ref[common]
        return diff.mean(), diff.std() / np.sqrt(len(diff))
    # один ран варианта (скрининг): его шум считаем таким же, как у референса
    var_std = var.std() if len(var) >= 2 else ref.std()
    return var.mean() - ref.mean(), np.sqrt(var_std**2 / len(var) + ref.std() ** 2 / len(ref))


def _verdict(delta: float, se: float) -> str:
    """Вердикт правила |Δ| > 2·SE с учётом направления метрики."""
    if np.isnan(se):
        return "нет оценки шума"
    gain = delta if MAXIMIZE else -delta
    if gain > 2 * se:
        return "лучше"
    if gain < -2 * se:
        return "хуже"
    return "в пределах шума"


def _key(experiment: str) -> str:
    """Метрика сравнения эксперимента: test только у final."""
    return f"test_{METRIC}" if experiment == "final" else f"val_{METRIC}"


def summarize(
    runs: pd.DataFrame, experiment: str | None = None, metrics: list[str] | None = None
) -> pd.DataFrame:
    """По эксперименту и варианту: n, mean и std метрик, MDE, Δ к референсу ± SE и вердикт.

    runs передаются целиком: референс может быть в другом эксперименте.
    """
    metrics = metrics or [f"val_{METRIC}"]
    selected = runs if experiment is None else runs[runs["experiment"] == experiment]
    rows = []
    for _, group in selected.groupby(["experiment", "variant"], sort=False):
        first = group.iloc[0]
        key = _key(first["experiment"])
        row: dict = {
            "experiment": first["experiment"],
            "variant": first["variant"],
            "n": len(group),
        }
        for m in metrics:
            row[f"{m}_mean"] = group[m].mean()
            row[f"{m}_std"] = group[m].std()
        row["mde"] = 2 * group[key].std() * np.sqrt(2 / len(group))
        reference = first["reference"]
        row |= {"reference": reference, "delta": np.nan, "se": np.nan, "verdict": ""}
        ref_exp, _, ref_variant = reference.partition("/")
        ref = runs[(runs["experiment"] == ref_exp) & (runs["variant"] == ref_variant)]
        if len(ref):
            delta, se = _delta(group.set_index("seed")[key], ref.set_index("seed")[key])
            row |= {"delta": delta, "se": se, "verdict": _verdict(delta, se)}
        elif reference:
            row["verdict"] = f"нет ранов референса {reference}"
        has_time = "train_time_sec" in group
        row["train_time_sec"] = group["train_time_sec"].mean() if has_time else np.nan
        row["commit"] = ", ".join(group["commit"].unique())
        rows.append(row)
    return pd.DataFrame(rows)


def _num(mean: float, std: float) -> str:
    """mean ± std; у одного рана std нет."""
    return f"{mean:.4g}" if np.isnan(std) else f"{mean:.4g} ± {std:.2g}"


def _markdown(table: pd.DataFrame, metrics: list[str]) -> str:
    """Таблица summarize в markdown (без tabulate: его нет в зависимостях)."""
    compared = table["reference"].astype(bool).any()
    extra = ["Δ ± SE", "вердикт"] if compared else ["MDE"]
    header = ["вариант", "n", *metrics, *extra, "train, с", "коммит"]
    lines = ["| " + " | ".join(header) + " |", "|" + " --- |" * len(header)]
    for row in table.to_dict("records"):
        if compared:
            delta = "—" if np.isnan(row["delta"]) else f"{row['delta']:+.3g}"
            if not np.isnan(row["se"]):
                delta += f" ± {row['se']:.2g}"
            values = [delta, row["verdict"] or "—"]
        else:
            values = ["—" if np.isnan(row["mde"]) else f"{row['mde']:.2g}"]
        cells = [
            row["variant"] or "—",
            row["n"],
            *(_num(row[f"{m}_mean"], row[f"{m}_std"]) for m in metrics),
            *values,
            "—" if np.isnan(row["train_time_sec"]) else f"{row['train_time_sec']:.0f}",
            row["commit"],
        ]
        lines.append("| " + " | ".join(str(cell) for cell in cells) + " |")
    return "\n".join(lines)


def experiment_block(runs: pd.DataFrame, experiment: str) -> str:
    """Markdown-блок эксперимента для карточки и results.md; у final — ещё и test."""
    metrics = [f"val_{METRIC}"]
    if experiment == "final":
        metrics.append(f"test_{METRIC}")
    table = summarize(runs, experiment, metrics)
    if table.empty:
        return "Ранов пока нет."
    refs = ", ".join(f"`{r}`" for r in table["reference"].unique() if r) or "нет"
    better = "больше" if MAXIMIZE else "меньше"
    head = f"Метрика сравнения `{_key(experiment)}`: {better} — лучше. Референс: {refs}."
    return head + "\n\n" + _markdown(table, metrics)


def write_reports() -> list[Path]:
    """Перегенерирует reports/results.md и блоки в reports/experiments/*.md; возвращает изменённые."""
    runs = load_runs()
    changed = []
    for card in sorted((REPORTS_DIR / "experiments").glob("*.md")):
        text = card.read_text()
        new = BLOCK.sub(lambda m: f"{m[1]}{experiment_block(runs, m[2])}\n{m[3]}", text)
        if new != text:
            card.write_text(new)
            changed.append(card)
    sections = [
        "# Результаты экспериментов",
        "Сгенерировано `uv run python -m src.report` из `runs/`, руками не править. "
        "Вердикт: |Δ| > 2·SE (`src/report.py`).",
    ]
    for exp in runs["experiment"].unique():
        card = f"experiments/{exp.removesuffix('-check')}.md"  # перепроверка — в карточке исходного
        link = f" · [карточка]({card})" if (REPORTS_DIR / card).exists() else ""
        sections += [f"## {exp}{link}", experiment_block(runs, exp)]
    results = REPORTS_DIR / "results.md"
    text = "\n\n".join(sections) + "\n"
    if not results.exists() or results.read_text() != text:
        results.write_text(text)
        changed.append(results)
    return changed


if __name__ == "__main__":
    changed = write_reports()
    print("\n".join(f"обновлён {path}" for path in changed) or "таблицы актуальны")
