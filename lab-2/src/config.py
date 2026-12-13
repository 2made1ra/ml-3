import argparse
from dataclasses import dataclass, replace

from src.results import check_new_run
from src.utils import is_smoke

# протокол экспериментов (task.md, «Протокол экспериментов»)
METRIC = "f1_macro"
MAXIMIZE = True
SEEDS = [42]
N_FOLDS = 4
LABELS = [3, 4, 5, 6, 7, 8]


@dataclass
class Config:
    """Все гиперпараметры эксперимента."""

    # эксперимент
    project: str = "dl-lab-2"
    tracker: str = "mlflow"  # mlflow | none (можно переопределить env TRACKER)
    experiment: str = "base"  # base | h<n> | tune-<имя> | <эксперимент>-check | final
    variant: str = "catboost"  # в base используем catboost, lightautoml и autogluon
    reference: str = ""  # <эксперимент>/<вариант>, с которым сравниваем
    seed: int = 42
    smoke: bool = False  # урезанный прогон SMOKE=1

    budget_sec: int = 0  # лимит поиска AutoML, у baseline поиска нет

    # CatBoost
    iterations: int = 1000
    depth: int = 6
    learning_rate: float = 0.05
    l2_leaf_reg: float = 3.0
    early_stopping_rounds: int = 100
    thread_count: int = 4
    loss_function: str = "MultiClass"
    eval_metric: str = "MultiClass"
    use_best_model: bool = True

    # Балансировка обучающей выборки в H1 и H2
    weight_power: float = 0.5
    smote_max_multiplier: int = 2
    smote_k_neighbors: int = 2

    @property
    def run_name(self) -> str:
        """Имя рана <experiment>-<variant>-s<seed>, у smoke — с суффиксом -smoke."""
        name = "-".join(part for part in (self.experiment, self.variant, f"s{self.seed}") if part)
        return f"{name}-smoke" if self.smoke else name

    @property
    def is_final(self) -> bool:
        """Финальный ран: только в нём считается test."""
        return self.experiment == "final"

    def override(self, items: list[str]) -> "Config":
        """Возвращает конфиг с полями из строк KEY=VALUE (флаг --set)."""
        cfg = self
        for item in items:
            key, value = item.split("=", 1)
            field_type = type(getattr(cfg, key))
            # bool("False") is True, поэтому bool разбирается явно
            parsed = value.lower() == "true" if field_type is bool else field_type(value)
            cfg = replace(cfg, **{key: parsed})
        return cfg

    def smoke_if_needed(self) -> "Config":
        """При SMOKE=1 возвращает урезанный конфиг для быстрой проверки, иначе себя."""
        if not is_smoke():
            return self
        # Сохраняем все строки, чтобы не потерять редкие классы.
        return replace(
            self,
            smoke=True,
            tracker="none",
            budget_sec=min(self.budget_sec, 5),
            iterations=min(self.iterations, 10),
            early_stopping_rounds=min(self.early_stopping_rounds, 3),
        )


def parse_cli() -> tuple[list[Config], int | None]:
    """Конфиги ранов из командной строки src.train, по одному на seed, и K для --benchmark."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--exp", required=True, help="base | h<n> | <эксперимент>-check | final")
    parser.add_argument("--variant", default=Config.variant)
    parser.add_argument("--ref", default="", help="<эксперимент>/<вариант> для сравнения")
    parser.add_argument("--seeds", type=int, nargs="+", default=SEEDS)
    parser.add_argument("--set", action="append", default=[], metavar="KEY=VALUE")
    parser.add_argument("--benchmark", type=int, metavar="K", help="замер K шагов без сохранения")
    args = parser.parse_args()
    base = Config(experiment=args.exp, variant=args.variant, reference=args.ref).override(args.set)
    seeds = args.seeds[:1] if is_smoke() else args.seeds  # smoke проверяет пайплайн, не шум
    configs = [replace(base, seed=seed).smoke_if_needed() for seed in seeds]
    if args.benchmark is None:
        for cfg in configs:
            check_new_run(cfg.run_name)  # все seeds до обучения: не падать на третьем
    return configs, args.benchmark
