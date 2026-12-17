"""Сверяет план из карточек со снимками из корня репозитория без запуска обучения."""

import argparse
import ast
import csv
import json
import math
import re
import shlex
import sys
from pathlib import Path

TRAIN = re.compile(r"(?:TRACKER=(?:none|mlflow) )?uv run (?:--locked )?python -m src\.train (.+)")
IDENTITY = {"experiment", "variant", "seed", "reference", "smoke"}


def protocol(lab: Path) -> tuple[list[int], str]:
    """Читает константы протокола из шаблона src/config.py без импорта зависимостей."""
    path = lab / "src/config.py"
    values = {}
    for node in ast.parse(path.read_text(encoding="utf-8"), filename=str(path)).body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            target = node.targets[0] if isinstance(node, ast.Assign) else node.target
            if isinstance(target, ast.Name) and target.id in {"SEEDS", "METRIC"}:
                values[target.id] = ast.literal_eval(node.value)
    seeds, metric = values.get("SEEDS"), values.get("METRIC")
    if not isinstance(seeds, (tuple, list)) or not seeds or any(type(s) is not int for s in seeds):
        raise ValueError(f"{path} — нужен непустой список целых SEEDS")
    if not isinstance(metric, str) or not metric:
        raise ValueError(f"{path} — нужна строка METRIC")
    return list(seeds), metric


def commands(lab: Path, exp: str, seeds: list[int]) -> list[argparse.Namespace]:
    """Извлекает из плана только строки запуска src.train для нужного эксперимента."""
    if not re.fullmatch(r"\w[\w.-]*", exp):
        raise ValueError(f"Недопустимое имя эксперимента {exp!r}")
    card = lab / "reports/experiments" / f"{exp.removesuffix('-check')}.md"
    confirmation = exp.endswith("-check")
    heading = "## Перепроверка" if confirmation else "## План"
    parser = argparse.ArgumentParser(prog=str(card), allow_abbrev=False, add_help=False)
    parser.add_argument("--exp", required=True)
    parser.add_argument("--variant", required=True)
    parser.add_argument("--ref", default="")
    parser.add_argument("--set", action="append", default=[])
    parser.add_argument("--seeds", type=int, nargs="+", required=confirmation, default=seeds)
    section = False
    result = []
    for line in card.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("## "):
            section = line == heading
        if not section or " -m src.train " not in line or line.startswith("#"):
            continue
        match = TRAIN.fullmatch(line)
        if not match:
            raise ValueError(f"{card} — проверьте формат команды src.train")
        flags = shlex.split(match[1])
        options = [flag.partition("=")[0] for flag in flags if flag.startswith("--")]
        if any(options.count(flag) > 1 for flag in ("--exp", "--variant", "--ref", "--seeds")):
            raise ValueError(f"{card} — повторять можно только --set")
        args = parser.parse_args(flags)
        if args.exp != exp or not re.fullmatch(r"\w[\w.-]*", args.variant):
            raise ValueError(f"{card} — проверьте --exp и --variant")
        if confirmation and (
            set(args.seeds) & set(seeds) or (result and args.seeds != result[0].seeds)
        ):
            raise ValueError(f"{card} — для перепроверки нужны общие свежие seeds")
        args.prefix = line[: match.start(1)]
        args.overrides = {}
        for item in args.set:
            key, sep, value = item.partition("=")
            if not sep or not key.isidentifier() or key in IDENTITY or key in args.overrides:
                raise ValueError(f"{card} — проверьте --set {key}")
            args.overrides[key] = value
        result.append(args)
    if not result:
        raise ValueError(f"{card} — в разделе «{heading[3:]}» нет команд src.train")
    return result


def preview(args: argparse.Namespace, missing: list[int]) -> str:
    """Собирает команду только для ещё не начатых прогонов."""
    flags = ["--exp", args.exp, "--variant", args.variant]
    if args.ref:
        flags.extend(["--ref", args.ref])
    for item in args.set:
        flags.extend(["--set", item])
    return args.prefix + shlex.join([*flags, "--seeds", *map(str, missing)])


def matches(actual: object, value: str) -> bool:
    """Сравнивает параметр из JSON со значением --set в карточке."""
    if isinstance(actual, bool):
        return str(actual).lower() == value.lower()
    if isinstance(actual, (float, int)):
        return actual == type(actual)(value)
    return actual == value


def verify(run: Path, args: argparse.Namespace, seed: int, metric: str, deep: bool) -> None:
    """Проверяет идентичность и полноту снимка. В режиме check читает разбиения прогнозов."""
    summary = json.loads((run / "summary.json").read_text(encoding="utf-8"))
    config, metrics = summary["config"], summary["metrics"]
    if not isinstance(metrics, dict) or not isinstance(config, dict):
        raise ValueError("некорректные поля metrics или config")
    clean = summary["git_dirty"] is False and summary["git_commit"]
    if summary["run_name"] != run.name or not clean:
        raise ValueError("проверьте run_name, git_commit и git_dirty")
    expected = {
        "experiment": args.exp,
        "variant": args.variant,
        "seed": seed,
        "reference": args.ref,
        "smoke": False,
    }
    for key, value in expected.items():
        if config[key] != value:
            raise ValueError(f"не совпадает config.{key}")
    for key, value in args.overrides.items():
        if not matches(config[key], value):
            raise ValueError(f"не совпадает --set {key}")
    final = args.exp == "final"
    required = [f"val_{metric}", "train_time_sec"]
    if final:
        required.extend([f"test_{metric}", "inference_time_sec"])
    elif any(k.startswith("test_") for k in metrics):
        raise ValueError("test-метрики до final")
    for key in required:
        if type(metrics[key]) not in (int, float) or not math.isfinite(metrics[key]):
            raise ValueError(f"некорректная метрика {key}")
    with (run / "history.csv").open(encoding="utf-8") as history:
        replay = final and (summary.get("source_run") or config.get("source"))
        if not history.readline().strip() or (not replay and not history.readline().strip()):
            raise ValueError("пустая история обучения")
    with (run / "predictions.csv").open(encoding="utf-8", newline="") as predictions:
        rows = csv.DictReader(predictions)
        first = next(rows, None)
        if not first or not first.get("split"):
            raise ValueError("нет прогнозов с полем split")
        if deep:
            splits = {first["split"]}
            splits.update(row["split"] for row in rows)
            if splits != ({"val", "test"} if final else {"val"}):
                raise ValueError("проверьте split в predictions.csv")


def main() -> int:
    """Показывает готовые и пропущенные прогоны. При конфликте команды не выдаёт."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["plan", "check"])
    parser.add_argument("lab", type=Path)
    parser.add_argument("experiments", nargs="+")
    parser.add_argument("--variant", help="выбрать один вариант из карточки")
    cli = parser.parse_args()
    seeds, metric = protocol(cli.lab)
    seen = set()
    pending = []
    for exp in cli.experiments:
        variants = commands(cli.lab, exp, seeds)
        if cli.variant:
            variants = [v for v in variants if v.variant == cli.variant]
            if not variants:
                raise ValueError(f"{exp} — вариант {cli.variant} не найден")
        for args in variants:
            missing = []
            for seed in args.seeds:
                run = cli.lab / "runs" / f"{exp}-{args.variant}-s{seed}"
                if run in seen:
                    raise ValueError(f"{run} — повтор в плане")
                seen.add(run)
                if not run.exists():
                    missing.append(seed)
                    continue
                try:
                    verify(run, args, seed, metric, cli.mode == "check")
                except (KeyError, ValueError, TypeError, OSError, csv.Error) as exc:
                    raise ValueError(f"{run} — {exc}") from exc
            total = len(args.seeds)
            detail = f", нет seeds {missing}" if missing else ""
            print(f"{exp}/{args.variant} — готово {total - len(missing)}/{total}{detail}")
            if missing:
                pending.append(preview(args, missing))
    if cli.mode == "plan" and pending:
        print(f"Предпросмотр для {cli.lab}/. Команды не запускались.")
        print(*pending, sep="\n")
    return int(cli.mode == "check" and bool(pending))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, SyntaxError, ValueError) as error:
        print(f"Ошибка — {error}", file=sys.stderr)
        sys.exit(2)
