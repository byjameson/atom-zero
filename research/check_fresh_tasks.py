"""Validate the fresh agent holdout: buggy code fails, reference code passes."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FRESH = ROOT / "examples/agent_loop_fresh"

FIXES = {
    "dedupe_preserve": (
        "def dedupe_preserve(items):\n"
        "    \"\"\"Return the items with duplicates removed, keeping first-seen order.\"\"\"\n"
        "    seen = set()\n"
        "    result = []\n"
        "    for item in items:\n"
        "        if item not in seen:\n"
        "            seen.add(item)\n"
        "            result.append(item)\n"
        "    return result\n"),
    "run_length_encode": (
        "def run_length_encode(text):\n"
        "    \"\"\"Encode runs as character plus count, e.g. ``aaabb`` -> ``a3b2``.\"\"\"\n"
        "    if not text:\n"
        "        return \"\"\n"
        "    result = []\n"
        "    current = text[0]\n"
        "    count = 0\n"
        "    for char in text:\n"
        "        if char == current:\n"
        "            count += 1\n"
        "        else:\n"
        "            result.append(f\"{current}{count}\")\n"
        "            current = char\n"
        "            count = 1\n"
        "    result.append(f\"{current}{count}\")\n"
        "    return \"\".join(result)\n"),
    "roman_to_int": (
        "def roman_to_int(text):\n"
        "    \"\"\"Convert a Roman numeral using I, V, X, L, C, D and M to an integer.\"\"\"\n"
        "    values = {\"I\": 1, \"V\": 5, \"X\": 10, \"L\": 50,\n"
        "              \"C\": 100, \"D\": 500, \"M\": 1000}\n"
        "    total = 0\n"
        "    for index, char in enumerate(text):\n"
        "        value = values[char]\n"
        "        if index + 1 < len(text) and values[text[index + 1]] > value:\n"
        "            total -= value\n"
        "        else:\n"
        "            total += value\n"
        "    return total\n"),
    "balanced_brackets": (
        "def balanced_brackets(text):\n"
        "    \"\"\"Return True if (), [] and {} are balanced and properly nested.\"\"\"\n"
        "    pairs = {\")\": \"(\", \"]\": \"[\", \"}\": \"{\"}\n"
        "    stack = []\n"
        "    for char in text:\n"
        "        if char in \"([{\":\n"
        "            stack.append(char)\n"
        "        elif char in pairs:\n"
        "            if not stack or stack.pop() != pairs[char]:\n"
        "                return False\n"
        "    return not stack\n"),
    "matrix_transpose": (
        "def matrix_transpose(matrix):\n"
        "    \"\"\"Return the transpose of a rectangular matrix as a list of lists.\"\"\"\n"
        "    return [list(row) for row in zip(*matrix)]\n"),
    "safe_divide": (
        "def safe_divide(a, b):\n"
        "    \"\"\"Return a / b, or None when b is zero instead of raising.\"\"\"\n"
        "    if b == 0:\n"
        "        return None\n"
        "    return a / b\n"),
}


def run_tests(directory: Path) -> int:
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "test_buggy.py", "-q"],
        cwd=directory, capture_output=True, text=True)
    return result.returncode


def main() -> int:
    report = {}
    for name, fix in FIXES.items():
        source = FRESH / name
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / name
            shutil.copytree(source, work)
            buggy_rc = run_tests(work)
            (work / "buggy.py").write_text(fix, encoding="utf-8")
            fixed_rc = run_tests(work)
        report[name] = {
            "buggy_fails": buggy_rc != 0,
            "fixed_passes": fixed_rc == 0,
        }
        print(name, report[name], flush=True)
    ok = all(row["buggy_fails"] and row["fixed_passes"]
             for row in report.values())
    print(json.dumps({"ok": ok, "tasks": report}, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
