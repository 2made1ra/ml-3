import argparse
from dataclasses import dataclass, replace

from src.results import check_new_run
from src.utils import is_smoke

# протокол экспериментов (task.md, «Протокол экспериментов»)
METRIC = "loss"  # основная метрика: по val_<METRIC> принимаются решения
MAXIMIZE = False  # True — чем больше METRIC, тем лучше
SEEDS = [42, 43, 44]  # повторы каждого варианта по умолчанию


@dataclass
class Config:
    """Все гиперпараметры эксперимента."""

    # эксперимент
    project: str = "dl-lab-N"
    tracker: str = "mlflow"  # mlflow | none (можно переопределить env TRACKER)
    experiment: str = "base"  # base | h<n> | tune-<имя> | <эксперимент>-check | final
    variant: str = ""  # вариант внутри эксперимента, например 256x3
    reference: str = ""  # <эксперимент>/<вариант>, с которым сравниваем
    seed: int = 42
    smoke: bool = False  # урезанный прогон SMOKE=1

    # данные
    batch_size: int = 64
    num_workers: int = 4
    data_fraction: float = 1.0  # доля train: быстрые прогоны и кривая по объёму данных

    # обучение
    epochs: int = 20
    lr: float = 1e-3
    weight_decay: float = 1e-4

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
        return replace(
            self,
            smoke=True,
            tracker="none",
            epochs=1,
            batch_size=min(self.batch_size, 16),
            num_workers=0,
            data_fraction=0.01,
        )


def parse_cli() -> tuple[list[Config], int | None]:
    """Конфиги ранов из командной строки src.train, по одному на seed, и K для --benchmark."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--exp", required=True, help="base | h<n> | <эксперимент>-check | final")
    parser.add_argument("--variant", default="")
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
