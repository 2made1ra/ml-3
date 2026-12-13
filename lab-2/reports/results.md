# Результаты экспериментов

Сгенерировано `uv run python -m src.report` из `runs/`, руками не править. Метрики val рассчитаны по всем OOF-прогнозам каждого цикла. Δ показывает разницу между вариантом и референсом.

## base · [карточка](experiments/base.md)

Чем больше `val_f1_macro`, тем лучше.

| вариант | циклов | val_f1_macro | val_balanced_accuracy | val_f1_weighted | train, с | коммит |
| --- | --- | --- | --- | --- | --- | --- |
| catboost | 1 | 0.2799 | 0.2805 | 0.5685 | 1.57 | d70b111 |
| lightautoml | 1 | 0.2721 | 0.2727 | 0.5634 | 97.6 | b6b75ef |
| autogluon | 1 | 0.2815 | 0.2839 | 0.5701 | 40.6 | cd8feaa |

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

## h3 · [карточка](experiments/h3.md)

Чем больше `val_f1_macro`, тем лучше. Референс — `base/lightautoml`.

| вариант | циклов | val_f1_macro | val_balanced_accuracy | val_f1_weighted | Δ | train, с | коммит |
| --- | --- | --- | --- | --- | --- | --- | --- |
| lightautoml-budget | 1 | 0.2785 | 0.2781 | 0.5691 | +0.00635 | 205 | 0278b1e |

## h4 · [карточка](experiments/h4.md)

Чем больше `val_f1_macro`, тем лучше. Референс — `base/lightautoml`.

| вариант | циклов | val_f1_macro | val_balanced_accuracy | val_f1_weighted | Δ | train, с | коммит |
| --- | --- | --- | --- | --- | --- | --- | --- |
| lightautoml-no-tuned | 1 | 0.2737 | 0.2741 | 0.5664 | +0.00158 | 8.14 | 0278b1e |

## h5 · [карточка](experiments/h5.md)

Чем больше `val_f1_macro`, тем лучше. Референс — `base/autogluon`.

| вариант | циклов | val_f1_macro | val_balanced_accuracy | val_f1_weighted | Δ | train, с | коммит |
| --- | --- | --- | --- | --- | --- | --- | --- |
| autogluon | 1 | 0.2815 | 0.2839 | 0.5701 | +0 | 40.7 | 4a86dbc |

## h6 · [карточка](experiments/h6.md)

Чем больше `val_f1_macro`, тем лучше. Референс — `base/autogluon`.

| вариант | циклов | val_f1_macro | val_balanced_accuracy | val_f1_weighted | Δ | train, с | коммит |
| --- | --- | --- | --- | --- | --- | --- | --- |
| autogluon | 1 | 0.2789 | 0.2844 | 0.5654 | -0.00262 | 39.9 | 4a86dbc |

## final · [карточка](experiments/final.md)

Чем больше `test_f1_macro`, тем лучше. Референс — `final/catboost-weights`.

| вариант | циклов | val_f1_macro | val_balanced_accuracy | val_f1_weighted | test_f1_macro | test_balanced_accuracy | test_f1_weighted | Δ | train, с | коммит |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| catboost-weights | 1 | 0.3277 | 0.3196 | 0.5736 | 0.3174 | 0.3175 | 0.5976 | — | 1.58 | ddf3880 |
| lightautoml-budget | 1 | 0.2785 | 0.2781 | 0.5691 | 0.2705 | 0.274 | 0.5773 | -0.0469 | 205 | ddf3880 |
| autogluon | 1 | 0.2815 | 0.2839 | 0.5701 | 0.2812 | 0.2859 | 0.5844 | -0.0363 | 40.6 | ddf3880 |
