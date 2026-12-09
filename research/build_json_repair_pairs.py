"""Build verified repair pairs inside the disjoint JSON family.

Each train task gets up to two mutants. A mutant must compile and fail pytest;
the canonical solution must pass. The SFT target is the canonical solution.
"""
from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from research.authored_json_family import TASKS

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "json_family_repair_v1" / "train.jsonl"
MANIFEST = ROOT / "data" / "json_family_repair_v1" / "manifest.json"


def run(code: str, tests: str) -> bool:
    with tempfile.TemporaryDirectory(prefix="json-repair-") as tmp:
        path = Path(tmp)
        (path / "solution.py").write_text(code, encoding="utf-8")
        (path / "test_solution.py").write_text(
            f"from solution import *\n\n{tests}\n", encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "test_solution.py"],
            cwd=path, capture_output=True, text=True, timeout=30)
        return proc.returncode == 0


def compiles(code: str) -> bool:
    try:
        ast.parse(code)
        return True
    except SyntaxError:
        return False


def mutants(code: str) -> list[str]:
    out = []
    first_return = re.sub(r"return ", "return None  # ", code, count=1)
    if first_return != code:
        out.append(first_return)
    if "==" in code:
        out.append(code.replace("==", "!=", 1))
    elif " + " in code:
        out.append(code.replace(" + ", " - ", 1))
    elif " in " in code:
        out.append(code.replace(" in ", " not in ", 1))
    elif "return " in code:
        out.append(re.sub(r"return ", "return 0  # ", code, count=1))
    return out


def main() -> int:
    rows = []
    manifest = []
    for task in TASKS:
        if task["split"] not in ("train1", "train2"):
            continue
        assert run(task["solution"], task["tests"]), task["name"]
        accepted = []
        for index, mutant in enumerate(mutants(task["solution"])):
            if not compiles(mutant) or mutant == task["solution"]:
                continue
            if run(mutant, task["tests"]):
                continue
            prompt = (
                "Fix this Python file so the tests pass. Return only the "
                "complete fixed file in one Python code block.\n\n"
                f"File: buggy.py\n{mutant}\n\n"
                f"Tests:\nfrom solution import *\n\n{task['tests']}\n\n"
                f"Test failure:\nAssertionError: tests failed"
            )
            rows.append({
                "user": prompt,
                "assistant": f"```python\n{task['solution'].rstrip()}\n```",
                "source": f"json_repair_{task['name']}_{index}",
            })
            accepted.append(index)
        manifest.append({"name": task["name"], "split": task["split"],
                         "mutants": accepted})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    MANIFEST.write_text(json.dumps({
        "tasks": len(manifest),
        "rows": len(rows),
        "per_task": manifest,
        "out": str(OUT),
    }, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"tasks": len(manifest), "rows": len(rows),
                      "out": str(OUT)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
