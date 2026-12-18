"""Собирает учебную версию отчёта из рабочей лаборатории."""

import argparse
import ast
import re
from pathlib import Path
from textwrap import fill, indent

import nbformat

LAB = Path(__file__).resolve().parent
REPO = "https://github.com/2made1ra/ml-3"
REPO_LAB = f"{REPO}/blob/f43a7906d9a50dcc990951e6a0ba407c5ecd1560/lab-2"
SHARED_IMPORTS = """import json
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.io as pio
from IPython.display import display
from plotly.graph_objects import Figure
from sklearn.metrics import log_loss

from src.config import LABELS, N_FOLDS, SEEDS, Config
from src.data import DATASET, TARGET, Fold, fingerprint, load_raw, load_splits
from src.export_mlflow import (
    FINAL_METRICS,
    FINAL_RUN_NAMES,
    IDENTITY_TAGS,
    METRICS,
    OPTIONAL_METRIC,
    PACKAGES,
    PARAMS,
    PART2_PARAMS,
    PART2_RUN_NAMES,
)
from src.report import class_scores, classification_metrics, load_runs, summarize
from src.results import Run, load_run
"""

REPORT_HELPERS = """
def _predictions(run: Run) -> pd.DataFrame:
    predictions = run.predictions
    if predictions is None:
        raise ValueError(f"У запуска {run.name} отсутствуют сохранённые прогнозы.")
    return predictions


def _read_roundtrip(path: Path) -> pd.DataFrame:
    # Парсер pandas 2.3.3 поддерживает round_trip, хотя аннотация read_csv его пропускает.
    return pd.read_csv(path, float_precision="round_trip")  # ty: ignore[no-matching-overload]
"""

# Уточняем типы в вынесенных функциях с аннотированными аргументами.
SOURCE_CORRECTIONS = {
    "eda-coverage": (
        ("profiles.drop(index=held_out.index)", "profiles.drop(index=held_out.index.tolist())"),
    ),
    "cb-classes": (("pred = run.predictions", "pred = _predictions(run)"),),
    "cb-errors": (
        ("pred = run.predictions", "pred = _predictions(run)"),
        ('cb_runs["H1 · веса"].predictions', '_predictions(cb_runs["H1 · веса"])'),
        ('cb_runs["Исходный"].predictions.loc', '_predictions(cb_runs["Исходный"]).loc'),
    ),
    "lama-base-code": (
        (
            "cb_runs[baseline_label].predictions[oof_keys]",
            "_predictions(cb_runs[baseline_label])[oof_keys]",
        ),
    ),
    "lama-comparison": (("pred = run.predictions", "pred = _predictions(run)"),),
    "lama-classes": (("pred = run.predictions", "pred = _predictions(run)"),),
    "lama-variant-weights": (
        ("columns=list(lama_names.values())", "columns=pd.Index(list(lama_names.values()))"),
    ),
    "lama-variant-classes": (("pred = run.predictions", "pred = _predictions(run)"),),
    "lama-choice-code": (('run.predictions["y_pred"]', '_predictions(run)["y_pred"]'),),
    "reuse-code": (
        (
            "baseline_oof = cb_runs[baseline_label].predictions",
            "baseline_oof = _predictions(cb_runs[baseline_label])",
        ),
    ),
    "ag-budget-code": (
        (
            'pd.read_csv(\n        Path("runs") / run.name / "predictions.csv", float_precision="round_trip"\n    )',
            '_read_roundtrip(Path("runs") / run.name / "predictions.csv")',
        ),
    ),
    "ag-candidate-scores-code": (
        (
            'columns=["Вариант", "Фолд", "Модель", "Δ score_val"]',
            'columns=pd.Index(["Вариант", "Фолд", "Модель", "Δ score_val"])',
        ),
    ),
    "ag-trial-folds-code": (
        (
            'columns=["Вариант", "Фолд", "Модель", "Причина"]',
            'columns=pd.Index(["Вариант", "Фолд", "Модель", "Причина"])',
        ),
    ),
    "final-results-code": (
        (
            'pd.read_csv(folder / "test_folds.csv", float_precision="round_trip")',
            '_read_roundtrip(folder / "test_folds.csv")',
        ),
    ),
    "final-overview-code": (
        (
            "    algorithms, sizes, package, settings = final_metadata[label]",
            "    device = run.device\n    assert device is not None\n    algorithms, sizes, package, settings = final_metadata[label]",
        ),
        ("run.device.upper()", "device.upper()"),
    ),
    "final-profiles-code": (
        (
            'pd.read_csv(\n        Path("runs") / run.name / "manual_predictions.csv", float_precision="round_trip"\n    )',
            '_read_roundtrip(Path("runs") / run.name / "manual_predictions.csv")',
        ),
    ),
    "final-mlflow-code": (
        (
            "for name, logged in final_mlflow.iterrows():",
            "for name, logged in final_mlflow.iterrows():\n    assert isinstance(name, str)",
        ),
    ),
}

# Входы и выходы фиксируют зависимости между ячейками отчёта.
STEPS = {
    "dataset-code": ("describe_dataset", "", "raw features", "Показывает состав исходной таблицы."),
    "eda-balance-plot": ("rating_figure", "counts", "fig_balance", "Строит распределение оценок."),
    "splits-code": ("describe_splits", "", "folds held_out", "Сверяет состав выборок по фолдам."),
    "eda-coverage": (
        "check_coverage",
        "profiles held_out folds",
        "pool",
        "Проверяет охват внешними фолдами.",
    ),
    "eda-near-code": (
        "check_similar_profiles",
        "folds features",
        "",
        "Сравнивает почти одинаковые профили.",
    ),
    "eda-tails-code": (
        "inspect_tails",
        "folds features",
        "eda_fit outside",
        "Проверяет длинные хвосты признаков.",
    ),
    "baseline-code": (
        "show_majority_baseline",
        "folds pool",
        "majority_oof",
        "Считает прогноз частого класса.",
    ),
    "baseline-oof": (
        "compare_baseline_oof",
        "majority_oof",
        "baseline_predictions cat_oof",
        "Сравнивает исходный CatBoost с прогнозом частого класса.",
    ),
    "cb-compare": (
        "compare_catboost_runs",
        "majority_oof",
        "cb_runs cb_comparison baseline_label baseline_run_name oof_keys",
        "Сопоставляет варианты CatBoost на общих OOF-строках.",
    ),
    "cb-classes": ("show_catboost_classes", "cb_runs", "cb_classes", "Сверяет метрики по классам."),
    "cb-errors": (
        "compare_catboost_errors",
        "cb_runs cb_classes",
        "",
        "Сопоставляет ошибки вариантов CatBoost.",
    ),
    "lama-base-code": (
        "show_lightautoml_base",
        "oof_keys cb_runs baseline_label baseline_run_name",
        "lama_run lama_oof lama_summary lama_history lama_columns",
        "Показывает метрики исходного LightAutoML по фолдам.",
    ),
    "lama-ensemble": (
        "show_lightautoml_weights",
        "lama_summary",
        "lama_names",
        "Показывает веса и роли признаков.",
    ),
    "lama-comparison": (
        "compare_lightautoml_baseline",
        "baseline_label cb_runs lama_run cb_comparison",
        "lama_methods",
        "Сопоставляет LightAutoML и CatBoost по OOF.",
    ),
    "lama-classes": (
        "show_lightautoml_errors",
        "lama_methods",
        "",
        "Разбирает ошибки LightAutoML по классам.",
    ),
    "lama-budget-code": (
        "compare_lightautoml_budget",
        "lama_run lama_summary oof_keys lama_oof lama_history lama_columns",
        "compare_lama_fold_runs h3_run h3_folds",
        "Показывает результаты поиска с увеличенным бюджетом.",
    ),
    "lama-variant-weights": (
        "compare_lightautoml_weights",
        "lama_run h3_run h4_run lama_summary h3_folds h4_folds lama_names",
        "lama_runs",
        "Сравнивает составы ансамблей LightAutoML.",
    ),
    "lama-variant-classes": (
        "compare_lightautoml_classes",
        "lama_runs lama_oof",
        "",
        "Сравнивает варианты по классам.",
    ),
    "lama-choice-code": (
        "choose_lightautoml_run",
        "lama_oof lama_runs lama_run",
        "lama_best_label lama_best_run_name",
        "Выбирает вариант LightAutoML по OOF macro F1.",
    ),
    "lama-validation-code": (
        "compare_part1_oof",
        "cb_runs baseline_label lama_runs lama_best_label majority_oof oof_keys",
        "part1_dir part1_runs part1_names part1_folds part1_repeats part1_oof",
        "Сопоставляет качество, время и память на OOF.",
    ),
    "lama-importance-code": (
        "show_permutation_importance",
        "part1_dir part1_names features part1_repeats part1_runs",
        "",
        "Показывает перестановочную важность и разброс.",
    ),
    "manual-profiles-code": (
        "show_manual_profiles",
        "part1_dir features raw",
        "manual_raw",
        "Проверяет и показывает ручные профили.",
    ),
    "manual-profile-aggregation-code": (
        "compare_part1_profiles",
        "part1_dir part1_names manual_raw part1_folds part1_runs",
        "prob_names fold_probs",
        "Сопоставляет прогнозы двух моделей на ручных профилях.",
    ),
    "lama-mlflow-code": (
        "show_part1_mlflow",
        "cb_runs baseline_label lama_runs part1_dir",
        "",
        "Сверяет и показывает выгрузку MLflow части I.",
    ),
    "reuse-code": (
        "check_shared_baseline",
        "folds held_out cb_runs baseline_label oof_keys majority_oof baseline_run_name cb_comparison",
        "split_hashes baseline_oof",
        "Подтверждает общие разбиения и baseline.",
    ),
    "ag-base-code": (
        "show_autogluon_base",
        "split_hashes oof_keys baseline_oof",
        "ag_run ag_summary ag_cfg ag_oof ag_folds",
        "Проверяет настройки базового AutoGluon.",
    ),
    "ag-feature-types-code": (
        "show_autogluon_features",
        "ag_folds features",
        "",
        "Показывает данные до и после генератора.",
    ),
    "ag-folds-code": (
        "show_autogluon_folds",
        "ag_run ag_folds ag_oof",
        "",
        "Сверяет метрики AutoGluon по фолдам.",
    ),
    "ag-ranking-code": (
        "show_autogluon_rankings",
        "ag_folds ag_cfg",
        "",
        "Показывает рейтинг моделей AutoGluon.",
    ),
    "ag-outcomes-code": (
        "show_autogluon_outcomes",
        "ag_folds",
        "",
        "Показывает пропуски и ошибки.",
    ),
    "ag-weights-code": (
        "show_autogluon_weights",
        "ag_folds",
        "",
        "Показывает веса ансамблей AutoGluon.",
    ),
    "ag-oof-code": (
        "compare_three_models_oof",
        "cb_runs baseline_label lama_runs lama_best_label ag_run oof_keys baseline_oof split_hashes",
        "ag_comparison_runs ag_comparison_oof",
        "Сопоставляет три модели на OOF.",
    ),
    "ag-budget-code": (
        "compare_autogluon_budget",
        "ag_run ag_summary ag_folds ag_cfg split_hashes oof_keys ag_oof",
        "ag_trials ag_trial_summaries ag_trial_folds ag_trial_oof ag_prob_columns",
        "Сверяет варианты AutoGluon и изменение состава ансамблей.",
    ),
    "ag-budget-oof-code": (
        "compare_budget_predictions",
        "ag_trial_oof ag_prob_columns",
        "ag_base_oof",
        "Проверяет точные изменения OOF-прогнозов H5.",
    ),
    "ag-ensemble-code": (
        "compare_autogluon_ensemble",
        "ag_trial_folds ag_folds",
        "ag_candidate_scores",
        "Сопоставляет ансамбль с лучшими отдельными моделями.",
    ),
    "ag-candidate-scores-code": (
        "show_candidate_score_changes",
        "ag_candidate_scores",
        "",
        "Показывает изменение оценок кандидатов на tune.",
    ),
    "ag-trial-folds-code": (
        "compare_autogluon_folds",
        "ag_trials ag_trial_folds ag_trial_oof",
        "",
        "Сопоставляет качество, время и состав по фолдам.",
    ),
    "ag-trial-classes-code": (
        "compare_autogluon_errors",
        "ag_base_oof ag_trial_oof",
        "",
        "Считает изменения ошибок и метрик по классам.",
    ),
    "ag-trial-choice-code": (
        "choose_autogluon_run",
        "ag_trial_oof ag_trials ag_trial_summaries",
        "ag_best_label ag_best_run_name",
        "Выбирает вариант AutoGluon по OOF macro F1.",
    ),
    "final-results-code": (
        "load_final_predictions",
        "held_out prob_names ag_comparison_runs split_hashes",
        "final_runs final_saved final_sources final_val final_test final_folds final_prob_columns",
        "Проверяет прогнозы исходных и финальных запусков.",
    ),
    "final-overview-code": (
        "show_final_overview",
        "final_sources lama_names final_runs",
        "lama_source",
        "Показывает итоговое сравнение и участников ансамблей.",
    ),
    "final-quality-code": (
        "show_final_quality",
        "final_runs final_val final_test",
        "",
        "Показывает метрики и затраты.",
    ),
    "final-fold-quality-code": (
        "show_final_fold_quality",
        "final_val final_folds ag_comparison_runs",
        "",
        "Сопоставляет macro F1 на внешних фолдах.",
    ),
    "final-test-classes-code": (
        "show_final_errors",
        "final_test",
        "",
        "Считает метрики и парные ошибки на test.",
    ),
    "final-profiles-code": (
        "compare_final_profiles",
        "manual_raw final_folds final_runs final_saved final_prob_columns prob_names fold_probs lama_source folds",
        "final_manual",
        "Сопоставляет три прогноза и проверяет новые категории.",
    ),
    "final-profile-sensitivity-code": (
        "show_profile_sensitivity",
        "manual_raw final_manual",
        "",
        "Сравнивает реакцию на изменения признаков.",
    ),
    "final-mlflow-code": (
        "show_final_mlflow",
        "",
        "",
        "Сверяет и показывает итоговую выгрузку MLflow.",
    ),
}

NAME_TYPES = {
    name: kind
    for kind, names in (
        ("list[str]", "features oof_keys part1_names ag_prob_columns final_prob_columns"),
        ("list[Fold]", "folds"),
        ("list[dict]", "h3_folds h4_folds lama_source"),
        ("range", "part1_folds part1_repeats final_folds"),
        ("Path", "part1_dir"),
        ("Figure", "fig_balance"),
        ("Run", "lama_run h3_run h4_run ag_run"),
        (
            "str",
            "baseline_label baseline_run_name lama_best_label lama_best_run_name ag_best_label ag_best_run_name",
        ),
        (
            "pd.DataFrame",
            "raw counts profiles held_out pool eda_fit outside majority_oof cat_oof cb_comparison lama_oof lama_history manual_raw fold_probs baseline_oof ag_oof ag_base_oof",
        ),
        (
            "dict[str, pd.DataFrame]",
            "baseline_predictions cb_classes part1_oof ag_comparison_oof ag_trial_oof final_val final_test final_manual",
        ),
        (
            "dict[str, Run]",
            "cb_runs lama_methods lama_runs part1_runs ag_comparison_runs ag_trials final_runs",
        ),
        ("Callable[..., tuple[Run, list[dict]]]", "compare_lama_fold_runs"),
    )
    for name in names.split()
}

INLINE_IMPORTS = {
    "project": "from src import report_steps as report",
    "eda-code": "from IPython.display import display\n\nfrom src.data import TARGET, unique_profiles",
    "eda-balance": "import pandas as pd",
    "eda-associations-code": "import numpy as np",
    "baseline-class-scores": "from src.report import class_scores",
    "lama-validation-confusion-code": "from sklearn.metrics import confusion_matrix",
}

EXAMPLES = {
    "baseline": (
        "CatBoost",
        "train.py",
        """prepared, weights, _ = prepare_fit(cfg, fit)
model.fit(
    prepared.drop(columns=TARGET), prepared[TARGET], sample_weight=weights,
    eval_set=(tune.drop(columns=TARGET), tune[TARGET]),
    early_stopping_rounds=cfg.early_stopping_rounds, use_best_model=cfg.use_best_model,
)""",
    ),
    "lama-base": (
        "LightAutoML",
        "lightautoml.py",
        """train = fit.reset_index(drop=True)
valid = tune.reset_index(drop=True)
result = model.fit_predict(train, roles={"target": TARGET}, valid_data=valid)""",
    ),
    "ag-base": (
        "AutoGluon",
        "autogluon.py",
        """generator = AutoMLPipelineFeatureGenerator()
generator.fit(fit.drop(columns=TARGET))
model.fit(
    train_data=fit, tuning_data=tune, time_limit=seconds,
    feature_generator=generator, **cfg.autogluon_fit_params,
)""",
    ),
}


def _function_body(source: str) -> str:
    lines = source.splitlines()
    for statement in reversed(ast.parse(source).body):
        if isinstance(statement, ast.Import | ast.ImportFrom):
            del lines[statement.lineno - 1 : statement.end_lineno]
    return "\n".join(lines).strip()


def _move_step(cell: nbformat.NotebookNode) -> str:
    name, parameters, results, doc = STEPS[cell.id]
    source = cell.source
    for before, after in SOURCE_CORRECTIONS.get(cell.id, ()):
        if source.count(before) != 1:
            raise ValueError(f"Не удалось уточнить типы в ячейке {cell.id}.")
        source = source.replace(before, after)
    inputs = parameters.split()
    outputs = results.split()
    if name == "rating_figure":
        source = source.removesuffix("\nfig_balance.show()")
    parameters_typed = ", ".join(f"{item}: {NAME_TYPES.get(item, 'dict')}" for item in inputs)
    output_types = ", ".join(NAME_TYPES.get(item, "dict") for item in outputs)
    return_type = f"tuple[{output_types}]" if len(outputs) > 1 else output_types or "None"
    body = f'"""{doc}"""\n{_function_body(source)}'
    if outputs:
        body += f"\nreturn {', '.join(outputs)}"
    signature = f"def {name}({parameters_typed}) -> {return_type}:\n"
    function = f"report.{name}"
    target = f"{', '.join(outputs)} = " if outputs else ""
    call = f"{target}{function}({', '.join(inputs)})"
    if len(call) > 100:
        if len(f"{target}{function}(") > 100:
            target = f"(\n{_argument_lines(outputs)}\n) = "
        call = f"{target}{function}(\n{_argument_lines(inputs)}\n)"
    cell.source = call
    if name == "rating_figure":
        cell.source += "\nfig_balance.show()"
    return signature + indent(body, "    ")


def _argument_lines(names: list[str]) -> str:
    return fill(", ".join(names) + ",", width=100, initial_indent="    ", subsequent_indent="    ")


def _add_reader_notes(notebook: nbformat.NotebookNode) -> None:
    cells = {cell.id: cell for cell in notebook.cells}
    cells["title"].source += (
        "\n\n**Краткий отчёт для просмотра.** Все результаты сохранены. "
        "Для повторного запуска полностью распакуйте `lab-2.zip` и откройте "
        "подробный `lab-2/lab-2.ipynb` из архива."
    )
    cells["setup"].source = f"""## 1. Подготовка

Для **Run All** откройте подробный ноутбук из распакованного архива. На macOS arm64 выполните `uv sync --locked --python 3.12.12` во внутренней папке `lab-2/`, выберите ядро `.venv/bin/python` и запустите все ячейки. Таблицы и графики пересчитываются из локальных данных и сохранённых результатов.

Полный код обучения находится в `src/` внутри архива. Команды и примеры отдельного повторного обучения приведены в `README.md`. [Репозиторий на GitHub]({REPO})

Ниже проверим окружение ядра. Версии библиотек каждого запуска сохранены в его `summary.json`."""
    for cell_id, (name, filename, snippet) in EXAMPLES.items():
        cells[cell_id].source += (
            f"\n\n**Фрагмент обучения {name} на одном фолде**\n\n"
            f"```python\n{snippet}\n```\n\n"
            f"Здесь показан вызов из полного пайплайна. [Код обучения]({REPO_LAB}/src/{filename})"
        )
    for cell in notebook.cells:
        if cell.cell_type == "markdown" and not cell.source.startswith("> **Вывод:**"):
            cell.source = re.sub(
                r"(?<=\]\()(?:reports|runs)/[^)\s]+",
                lambda link: f"{REPO_LAB}/{link[0]}",
                cell.source,
            )


def prepare(staging: Path) -> None:
    """Создаёт ноутбук и модуль отчёта в отдельном каталоге."""
    staging = staging.resolve()
    if staging == LAB or staging.is_relative_to(LAB) or LAB.is_relative_to(staging):
        raise ValueError("Укажите отдельный каталог сборки вне рабочей лаборатории.")
    notebook_path = staging / "lab-2.ipynb"
    module_path = staging / "src" / "report_steps.py"
    for path in (notebook_path, module_path):
        if path.exists() or path.is_symlink() or not path.resolve().is_relative_to(staging):
            raise FileExistsError(f"Выберите свободный путь внутри каталога сборки: {path}")

    notebook = nbformat.read(LAB / "lab-2.ipynb", as_version=4)
    nbformat.validate(notebook)
    _add_reader_notes(notebook)
    notebook.cells = [cell for cell in notebook.cells if cell.id != "dev-autoreload"]
    functions = []
    for cell in notebook.cells:
        if cell.cell_type != "code":
            continue
        if cell.source.startswith("# user-owned"):
            raise ValueError(f"Ячейка {cell.id} принадлежит автору.")
        if cell.id in STEPS:
            functions.append(_move_step(cell))
        elif cell.id == "project":
            cell.source = f"{INLINE_IMPORTS[cell.id]}\n{cell.source}"
        elif cell.id in INLINE_IMPORTS:
            cell.source = f"{INLINE_IMPORTS[cell.id]}\n\n{cell.source}"
        cell.outputs = []
        cell.execution_count = None

    module = '"""Вычисления отчёта из рабочей версии ноутбука."""\n\n'
    module += SHARED_IMPORTS + "\n" + REPORT_HELPERS + "\n\n" + "\n\n\n".join(functions) + "\n"
    ast.parse(module)
    notebook.metadata.kernelspec = {
        "display_name": "Python 3 (ЛР2)",
        "language": "python",
        "name": "python3",
    }
    nbformat.validate(notebook)
    module_path.parent.mkdir(parents=True, exist_ok=True)
    with module_path.open("x", encoding="utf-8") as file:
        file.write(module)
    with notebook_path.open("x", encoding="utf-8") as file:
        nbformat.write(notebook, file)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Собирает учебную версию отчёта в отдельной папке")
    parser.add_argument("staging", type=Path, help="каталог сборки лабораторной")
    prepare(parser.parse_args().staging)
