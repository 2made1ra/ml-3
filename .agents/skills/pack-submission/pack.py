"""Prepare a submission notebook or check an existing, executed submission.

Usage (from the repo root):
    uv run --project lab-N python .agents/skills/pack-submission/pack.py lab-N/lab-N.ipynb -o <staging>/lab-N.ipynb
    uv run --project lab-N python .agents/skills/pack-submission/pack.py --check <staging>/lab-N.ipynb

Pass an explicit, new staging path when preparing either deliverable. Packing keeps
source modules external, preserves outputs and execution counts, and removes dev-only
lines and marker lines. Prepare the short preview separately from the detailed notebook
in the companion archive. Verify both after a real Run All.
"""

import argparse
import ast
import json
import re
import sys
from pathlib import Path
from typing import cast

import nbformat
from nbformat import NotebookNode, ValidationError

DEV_ONLY = "# dev-only"
USER_OWNED = "# user-owned"
SRC_MENTION = re.compile(r"\bsrc\.")


class PackError(Exception):
    """The input or destination is unsuitable for packaging."""


def read_notebook(path: Path) -> NotebookNode:
    """Validate the original structure before nbformat can repair cell IDs."""
    text = path.read_text(encoding="utf-8")
    try:
        raw = json.loads(text)
    except json.JSONDecodeError as error:
        raise PackError(
            f"{path}: invalid JSON at line {error.lineno}, column {error.colno}"
        ) from error
    if (
        not isinstance(raw, dict)
        or raw.get("nbformat") != 4
        or not isinstance(raw.get("cells"), list)
    ):
        raise PackError(f"{path}: expected a version 4 notebook with a cell list")

    seen: set[str] = set()
    for index, cell in enumerate(raw["cells"], 1):
        cell_id = cell.get("id") if isinstance(cell, dict) else None
        if not isinstance(cell_id, str) or not cell_id:
            raise PackError(f"{path}: cell at position {index} has no valid ID")
        if cell_id in seen:
            raise PackError(f"{path}: duplicate cell ID {cell_id!r} at position {index}")
        seen.add(cell_id)

    try:
        nbformat.validate(raw)
    except ValidationError as error:
        location = list(error.absolute_path)
        label = ""
        if len(location) > 1 and location[0] == "cells" and isinstance(location[1], int):
            label = f"cell {raw['cells'][location[1]]['id']!r}: "
        raise PackError(f"{path}: {label}invalid notebook structure: {error.message}") from error
    return nbformat.reads(text, as_version=4)


def require_execution(nb: NotebookNode, *, allow_blank: bool = False) -> None:
    """Require an error-free execution with exact counters from 1 through N."""
    issues = []
    ordinal = 0
    previous = 0
    seen: dict[int, str] = {}
    for cell in nb.cells:
        if cell.cell_type != "code":
            continue
        label = f"cell {cell.id!r}"
        if any(output.output_type == "error" for output in cell.outputs):
            issues.append(f"{label}: saved execution error")
        if not cell.source.strip():
            if not allow_blank or cell.execution_count is not None or cell.outputs:
                issues.append(f"{label}: blank code cell; remove it before Run All")
            continue

        ordinal += 1
        count = cell.execution_count
        if count is None:
            issues.append(f"{label}: unexecuted code (missing execution count)")
            continue
        if count in seen:
            issues.append(
                f"{label}: duplicate execution count {count} (also in cell {seen[count]!r})"
            )
        elif count < previous:
            issues.append(f"{label}: execution count {count} is out of order after {previous}")
        elif count != ordinal:
            issues.append(f"{label}: execution count {count}, expected {ordinal}")
        seen.setdefault(count, cell.id)
        previous = count

    if not ordinal:
        issues.append("no executable code cells")
    if issues:
        raise PackError("\n".join(issues))


def parse_code(source: str, where: str) -> ast.Module | None:
    # Blank IPython magics and shell commands while preserving their line numbers.
    lines = ["" if line.lstrip().startswith(("%", "!")) else line for line in source.splitlines()]
    try:
        return ast.parse("\n".join(lines))
    except SyntaxError as e:
        if SRC_MENTION.search(source):
            raise PackError(f"{where}: cannot parse code ({e.msg}, line {e.lineno})") from e
        return None


def src_imports(tree: ast.Module, where: str) -> list[ast.ImportFrom]:
    found = []
    for node in tree.body:
        if isinstance(node, ast.Import) and any(a.name.split(".")[0] == "src" for a in node.names):
            raise PackError(f"{where}:{node.lineno}: use `from src.<module> import name`")
        if isinstance(node, ast.ImportFrom):
            if node.level > 0 or node.module == "src":
                raise PackError(f"{where}:{node.lineno}: use `from src.<module> import name`")
            if node.module and node.module.startswith("src."):
                found.append(node)
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.ImportFrom)
            and node.module
            and node.module.startswith("src.")
            and node not in found
        ):
            raise PackError(f"{where}:{node.lineno}: src imports must be at top level")
    return found


def is_main_guard(node: ast.stmt) -> bool:
    if not isinstance(node, ast.If) or not isinstance(node.test, ast.Compare):
        return False
    t = node.test
    return (
        isinstance(t.left, ast.Name)
        and t.left.id == "__name__"
        and len(t.comparators) == 1
        and isinstance(t.comparators[0], ast.Constant)
        and t.comparators[0].value == "__main__"
    )


def rewrite(source: str, imports: list[ast.ImportFrom], drop: tuple[ast.stmt, ...] = ()) -> str:
    """Removes src imports (keeping assignments for aliases) and the `drop` blocks."""
    lines = source.splitlines()
    replacements: dict[int, list[str]] = {}
    removed: set[int] = set()
    for node in [*imports, *drop]:
        span = range(node.lineno - 1, cast(int, node.end_lineno))
        removed.update(span)
        if isinstance(node, ast.ImportFrom):
            first = lines[node.lineno - 1]
            indent = first[: len(first) - len(first.lstrip())]
            replacements[node.lineno - 1] = [
                f"{indent}{a.asname} = {a.name}"
                for a in node.names
                if a.asname and a.asname != a.name
            ]
    out = []
    for i, line in enumerate(lines):
        if i in replacements:
            out.extend(replacements[i])
        if i not in removed:
            out.append(line)
    return re.sub(r"\n{4,}", "\n\n\n", "\n".join(out)).strip("\n")


def strip_dev_only(source: str) -> str:
    """Removes `# dev-only` lines and `# user-owned` marker lines."""
    return "".join(
        line
        for line in source.splitlines(keepends=True)
        if not line.rstrip().endswith(DEV_ONLY) and line.strip() != USER_OWNED
    )


class Inliner:
    def __init__(self, src_dir: Path):
        self.src_dir = src_dir
        self.done: set[str] = set()
        self._visiting: set[str] = set()

    def module_cells(self, module: str) -> list[str]:
        """Code of a module and its src dependencies (dependencies first), each module once."""
        if module in self.done:
            return []
        if module in self._visiting:
            raise PackError(f"circular import in src: {module}")
        path = self.src_dir / f"{module.replace('.', '/')}.py"
        if not path.exists():
            raise PackError(f"file not found: {path}")
        self._visiting.add(module)
        where = f"src/{path.relative_to(self.src_dir)}"
        source = strip_dev_only(path.read_text(encoding="utf-8"))
        tree = parse_code(source, where)
        if tree is None:
            raise PackError(f"{where}: cannot parse module for legacy inlining")
        imports = src_imports(tree, where)
        cells = []
        for node in imports:
            cells += self.module_cells(cast(str, node.module).removeprefix("src."))
        guards = tuple(node for node in tree.body if is_main_guard(node))
        body = rewrite(source, imports, guards)
        cells.append(f"# ---- {where} ----\n{body}")
        self._visiting.discard(module)
        self.done.add(module)
        return cells


def pack(
    nb_path: Path, out_path: Path, clear_outputs: bool = False, *, inline_src: bool = False
) -> list[str]:
    """Prepare a new staging notebook and return warnings that require a real rerun."""
    if nb_path.resolve() == out_path.resolve():
        raise PackError("the output path must differ from the input notebook")
    nb = read_notebook(nb_path)
    require_execution(nb, allow_blank=True)
    inliner = Inliner(nb_path.parent / "src") if inline_src else None
    new_cells = []
    removed_development_code = False
    for cell in nb.cells:
        if cell.cell_type != "code":
            new_cells.append(cell)
            continue
        source = strip_dev_only(cell.source)
        removed_development_code |= source != cell.source
        if inliner is not None:
            where = f"cell {cell.id!r}"
            tree = parse_code(source, where)
            imports = src_imports(tree, where) if tree else []
            for node in imports:
                for code in inliner.module_cells(cast(str, node.module).removeprefix("src.")):
                    new_cells.append(nbformat.v4.new_code_cell(code))
            if imports:
                source = rewrite(source, imports)
        if not source.strip():
            continue
        cell.source = source
        if clear_outputs:
            cell.outputs, cell.execution_count = [], None
        new_cells.append(cell)
    nb.cells = new_cells

    if not any(cell.cell_type == "code" for cell in nb.cells):
        raise PackError("there are no executable code cells left after preparation")
    warnings = []
    if removed_development_code:
        warnings.append(
            "Development-only lines or markers were removed; saved execution may have gaps."
        )
    if inline_src:
        warnings.append("Legacy source inlining changed the executable notebook.")
        warnings.extend(
            f"cell {cell.id!r}: `src.` is still referenced"
            for cell in nb.cells
            if cell.cell_type == "code"
            and SRC_MENTION.search(cell.source)
            and not cell.source.startswith("# ---- src/")
        )
    if clear_outputs:
        warnings.append("Outputs and execution counts were cleared explicitly.")
    if warnings:
        warnings.append("Draft only: perform a real Run All, then use --check before submission.")
    else:
        require_execution(nb)

    nbformat.validate(nb)
    prepared = nbformat.writes(nb) + "\n"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with out_path.open("x", encoding="utf-8") as stream:
            stream.write(prepared)
    except FileExistsError as error:
        raise PackError(
            f"{out_path} already exists. Use --check to verify it or -o with a new staging path."
        ) from error
    return warnings


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("notebook", type=Path)
    parser.add_argument(
        "-o", "--output", type=Path, help="explicit new staging path, required when preparing"
    )
    parser.add_argument(
        "--check", action="store_true", help="read-only validation of a notebook after Run All"
    )
    parser.add_argument(
        "--clear-outputs", action="store_true", help="legacy draft with outputs and counts cleared"
    )
    parser.add_argument(
        "--inline-src", action="store_true", help="legacy source inlining; requires a real Run All"
    )
    args = parser.parse_args()

    if args.check and (args.output is not None or args.clear_outputs or args.inline_src):
        parser.error("--check cannot be combined with writing options")
    if not args.check and args.output is None:
        parser.error("preparing a notebook requires -o with an explicit new staging path")

    try:
        if args.check:
            require_execution(read_notebook(args.notebook))
            print(f"Checked: {args.notebook}")
            return
        warnings = pack(args.notebook, args.output, args.clear_outputs, inline_src=args.inline_src)
    except (PackError, OSError) as error:
        sys.exit(f"Error: {error}")
    for warning in warnings:
        print(f"Warning: {warning}")
    print(f"{'Staging draft' if warnings else 'Prepared staging notebook'}: {args.output}")


if __name__ == "__main__":
    main()
