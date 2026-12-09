"""Validate the authored code holdout itself."""
from __future__ import annotations

import re
import subprocess
import sys

from research.authored_code_holdout import TASKS


def _run(code: str, tests: str, path) -> bool:
    path.mkdir(parents=True, exist_ok=True)
    (path / "solution.py").write_text(code, encoding="utf-8")
    (path / "test_solution.py").write_text(
        f"from solution import *\n\n{tests}\n", encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "test_solution.py"],
        cwd=path, capture_output=True, text=True, timeout=30)
    return proc.returncode == 0


def _entry(starter: str) -> str:
    return re.search(r"def\s+(\w+)\s*\(", starter).group(1)


def test_holdout_has_24_unique_tasks() -> None:
    names = [task["name"] for task in TASKS]
    assert len(TASKS) == 24
    assert len(set(names)) == 24
    assert sum(task["kind"] == "implement" for task in TASKS) == 8
    assert sum(task["kind"] == "repair" for task in TASKS) == 16


def test_every_solution_passes(tmp_path) -> None:
    for task in TASKS:
        assert _run(task["solution"], task["tests"],
                    tmp_path / task["name"] / "solution"), task["name"]


def test_every_starter_fails(tmp_path) -> None:
    for task in TASKS:
        assert not _run(task["starter"], task["tests"],
                        tmp_path / task["name"] / "starter"), task["name"]


def test_authored_report_shows_no_transfer() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "research/results/authored_code_delta.json").read_text(
            encoding="utf-8"))
    assert report["parent"]["passed"] == 11
    assert report["update6"]["passed"] == 11
    assert report["delta"] == 0
    assert report["transfer_gate"]["passed"] is False


def test_repair_objective_gains_two_tasks() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "research/results/authored_code_repair_delta.json").read_text(
            encoding="utf-8"))
    assert report["parent"]["passed"] == 11
    assert report["repair_objective"]["passed"] == 13
    assert report["delta"] == 2
    assert report["gate"]["passed"] is True
    assert report["repair_objective"]["by_kind"]["implement"] == {
        "passed": 5, "total": 8}
    assert report["repair_objective"]["by_kind"]["repair"] == {
        "passed": 8, "total": 16}


def test_repair_full_gate_is_rejected() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "research/results/repair_objective_full_gate.json").read_text(
            encoding="utf-8"))
    assert report["verdict"] == "rejected"
    assert report["gate"]["passed"] is False
    assert report["parent"]["new"]["passed"] == 27
    assert report["update"]["new"]["passed"] == 25
    assert report["parent"]["retention"]["passed"] == 12
    assert report["update"]["retention"]["passed"] == 11
    assert report["parent"]["clean_41_99"]["passed"] == 29
    assert report["update"]["clean_41_99"]["passed"] == 29
    assert report["parent"]["clean_41_99_raw"]["passed"] == 30
    assert report["update"]["clean_41_99_raw"]["passed"] == 30
    assert all(report["gate"]["complete"].values())
