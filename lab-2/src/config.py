import argparse
from dataclasses import asdict, dataclass, replace

from src.results import check_new_run
from src.utils import is_smoke

# протокол экспериментов (task.md, «Протокол экспериментов»)
METRIC = "f1_macro"
MAXIMIZE = True
SEEDS = [42]
N_FOLDS = 4
LABELS = [3, 4, 5, 6, 7, 8]
# усложнение: на Mac дочерние процессы joblib при подборе ролей не нашли libomp.
LAMA_READER_JOBS = 1
AUTOGLUON_BUDGETS = {"base": (60, 5), "h5": (180, 15), "h6": (60, 5)}  # полный и smoke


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

    budget_sec: int | None = None  # лимит AutoML на один фолд
    thread_count: int = 4
    loss_function: str = "MultiClass"
    eval_metric: str = "MultiClass"
    fit_weighted_ensemble: bool = True  # AutoGluon

    # CatBoost
    iterations: int = 1000
    depth: int = 6
    learning_rate: float = 0.05
    l2_leaf_reg: float = 3.0
    early_stopping_rounds: int = 100
    use_best_model: bool = True

    # Балансировка обучающей выборки в H1 и H2
    weight_power: float = 0.5
    smote_max_multiplier: int = 2
    smote_k_neighbors: int = 2

    def __post_init__(self) -> None:
        if self.is_lightautoml:
            self.loss_function = self.eval_metric = "crossentropy"
            if self.budget_sec is None:
                self.budget_sec = 180 if self.variant == "lightautoml-budget" else 60
            if self.budget_sec <= 0:
                raise ValueError("Лимит поиска LightAutoML должен быть положительным")
        elif self.is_autogluon:
            self.eval_metric = "log_loss"
            if self.budget_sec is None:
                self.budget_sec = AUTOGLUON_BUDGETS["base"][0]
            if self.budget_sec <= 0:
                raise ValueError("Лимит AutoGluon должен быть положительным")
        else:
            self.budget_sec = 0

    @property
    def is_lightautoml(self) -> bool:
        """Определяет, обучается ли в этом варианте LightAutoML."""
        return self.variant in {"lightautoml", "lightautoml-budget", "lightautoml-no-tuned"}

    @property
    def is_autogluon(self) -> bool:
        """Определяет, обучается ли в этом варианте AutoGluon."""
        return self.variant == "autogluon"

    @property
    def autogluon_fit_params(self) -> dict:
        """Возвращает параметры обучения AutoGluon."""
        return {
            "presets": "medium_quality",
            "num_cpus": self.thread_count,
            "num_gpus": 0,
            "fit_strategy": "sequential",
            "num_bag_folds": 0,
            "num_stack_levels": 0,
            "dynamic_stacking": False,
            "refit_full": False,
            "calibrate": False,
            "excluded_model_types": ["FASTAI"],
            "fit_weighted_ensemble": self.fit_weighted_ensemble,
        }

    @property
    def autogluon_learner_kwargs(self) -> dict[str, int]:
        """Возвращает порог редких классов и seed для AutoGluon."""
        return {"label_count_threshold": 1, "random_state": self.seed}

    @property
    def use_algos(self) -> str | list[list[str]]:
        """Возвращает набор кандидатов LightAutoML для текущего варианта."""
        if self.variant == "lightautoml-no-tuned":
            return [["lgb", "linear_l2", "cb"]]
        return "auto"

    def parameters(self) -> dict:
        """Возвращает параметры запуска для слепка и MLflow."""
        params = asdict(self)
        del params["fit_weighted_ensemble"]
        if self.is_lightautoml or self.is_autogluon:
            for key in (
                "iterations",
                "depth",
                "learning_rate",
                "l2_leaf_reg",
                "early_stopping_rounds",
                "use_best_model",
                "weight_power",
                "smote_max_multiplier",
                "smote_k_neighbors",
            ):
                del params[key]
        if self.is_lightautoml:
            params.update(
                use_algos=self.use_algos,
                task="multiclass",
                cpu_limit=self.thread_count,
                gpu_ids="",
                reader_n_jobs=LAMA_READER_JOBS,
            )
        elif self.is_autogluon:
            del params["loss_function"], params["thread_count"]
            params.update(
                problem_type="multiclass",
                tuning_data="tune",
                feature_generator="AutoMLPipelineFeatureGenerator (fit only)",
                **self.autogluon_fit_params,
                **self.autogluon_learner_kwargs,
            )
        return params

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
            if (
                cfg.is_autogluon
                and key == "fit_weighted_ensemble"
                and value.lower()
                not in {
                    "true",
                    "false",
                }
            ):
                raise ValueError("Для fit_weighted_ensemble укажите true или false")
            field_type = type(getattr(cfg, key))
            # bool("False") is True, поэтому bool разбирается явно
            parsed = value.lower() == "true" if field_type is bool else field_type(value)
            cfg = replace(cfg, **{key: parsed})
        return cfg

    def smoke_if_needed(self) -> "Config":
        """При SMOKE=1 включает проверку пайплайна и отключает трекер."""
        if not is_smoke():
            return self
        if self.is_final:
            return replace(self, smoke=True, tracker="none")
        limit = 15 if self.variant == "lightautoml-budget" else 5
        if self.is_autogluon and self.experiment in AUTOGLUON_BUDGETS:
            full_budget, limit = AUTOGLUON_BUDGETS[self.experiment]
            if self.budget_sec != full_budget:
                raise ValueError(
                    f"Для {self.experiment}/autogluon задайте budget_sec={full_budget}"
                )
        # Сохраняем все строки, чтобы не потерять редкие классы.
        return replace(
            self,
            smoke=True,
            tracker="none",
            budget_sec=min(self.budget_sec or 0, limit),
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
    parser.add_argument(
        "--benchmark",
        type=int,
        metavar="K",
        help="замер без сохранения на K деревьях CatBoost или с лимитом K секунд для AutoML",
    )
    args = parser.parse_args()
    base = Config(experiment=args.exp, variant=args.variant, reference=args.ref).override(args.set)
    if (args.exp == "final" or base.is_final) and (
        args.set or args.benchmark is not None or args.seeds != SEEDS
    ):
        parser.error("Для final используйте seed 42 без --set и --benchmark")
    seeds = args.seeds[:1] if is_smoke() else args.seeds  # smoke проверяет пайплайн, не шум
    configs = [replace(base, seed=seed).smoke_if_needed() for seed in seeds]
    if args.benchmark is None:
        for cfg in configs:
            check_new_run(cfg.run_name)  # все seeds до обучения: не падать на третьем
    return configs, args.benchmark
