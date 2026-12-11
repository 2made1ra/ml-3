"""Print a notebook's markdown cells with their ids, to diff a draft against the author's edits.

Usage: markdown_cells.py <notebook.ipynb | ->   (- reads the notebook from stdin)
"""

import json
import sys
from pathlib import Path

text = sys.stdin.read() if sys.argv[1] == "-" else Path(sys.argv[1]).read_text(encoding="utf-8")
for cell in json.loads(text)["cells"]:
    if cell["cell_type"] == "markdown":
        print(f"=== cell {cell.get('id')} ===\n{''.join(cell['source'])}\n")
