# Результаты экспериментов

Сгенерировано `uv run python -m src.report` из `runs/`, руками не править. Метрики val рассчитаны по всем OOF-прогнозам каждого цикла. Δ показывает разницу между вариантом и референсом.

## base · [карточка](experiments/base.md)

Чем больше `val_f1_macro`, тем лучше.

| вариант | циклов | val_f1_macro | val_balanced_accuracy | val_f1_weighted | train, с | коммит |
| --- | --- | --- | --- | --- | --- | --- |
| catboost | 1 | 0.2799 | 0.2805 | 0.5685 | 1.57 | d70b111 |
| lightautoml | 1 | 0.2721 | 0.2727 | 0.5634 | 97.6 | b6b75ef |

## h1 · [карточка](experiments/h1.md)

Чем больше `val_f1_macro`, тем лучше. Референс — `base/catboost`.

| вариант | циклов | val_f1_macro | val_balanced_accuracy | val_f1_weighted | Δ | train, с | коммит |
| --- | --- | --- | --- | --- | --- | --- | --- |
| catboost-weights | 1 | 0.3277 | 0.3196 | 0.5736 | +0.0478 | 1.58 | 7b0c15a |

## h2 · [карточка](experiments/h2.md)

Чем больше `val_f1_macro`, тем лучше. Референс — `base/catboost`.

| вариант | циклов | val_f1_macro | val_balanced_accuracy | val_f1_weighted | Δ | train, с | коммит |
| --- | --- | --- | --- | --- | --- | --- | --- |
| catboost-smote | 1 | 0.2915 | 0.2959 | 0.5681 | +0.0116 | 2.59 | 7b0c15a |
