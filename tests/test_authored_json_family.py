"""Validate the third authored task family (JSON/dict transformations)."""
from __future__ import annotations

import os
import re
import subprocess
import sys

from research.authored_json_family import TASKS


def _run(code: str, tests: str, path) -> bool:
    path.mkdir(parents=True, exist_ok=True)
    (path / "solution.py").write_text(code, encoding="utf-8")
    (path / "test_solution.py").write_text(
        f"from solution import *\n\n{tests}\n", encoding="utf-8")
    proc = subprocess.Popen(
        [sys.executable, "-m", "pytest", "-q", "test_solution.py"],
        cwd=path, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        proc.communicate(timeout=30)
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                capture_output=True, text=True)
        else:
            proc.kill()
        proc.communicate()
        return False
    return proc.returncode == 0


def test_family_has_20_tasks_and_three_splits() -> None:
    assert len(TASKS) == 20
    assert len({task["name"] for task in TASKS}) == 20
    counts = {}
    for task in TASKS:
        counts[task["split"]] = counts.get(task["split"], 0) + 1
    assert counts == {"train1": 6, "train2": 6, "holdout": 8}


def test_every_solution_passes(tmp_path) -> None:
    for task in TASKS:
        assert _run(task["solution"], task["tests"],
                    tmp_path / task["name"] / "solution"), task["name"]


def test_every_starter_fails(tmp_path) -> None:
    for task in TASKS:
        assert not _run(task["starter"], task["tests"],
                        tmp_path / task["name"] / "starter"), task["name"]


def test_update1_ties_the_baseline() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]

    def load(name: str) -> dict:
        data = json.loads(
            (root / "research/results" / name).read_text(encoding="utf-8"))
        return {
            "passed": data["passed"],
            "failures": [row["name"] for row in data["results"]
                         if not row["success"]],
        }

    baseline = load("authored_json_baseline_kl2.json")
    update1 = load("authored_json_update1.json")
    assert baseline["passed"] == 5
    assert update1["passed"] == 5
    assert baseline["failures"] == update1["failures"]


def test_json_sequence_is_rejected_at_step1() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "research/results/continual_json_sequence.json").read_text(
            encoding="utf-8"))
    assert report["verdict"] == "rejected at update1"
    assert report["family_gate"]["passed"] is False
    assert report["update2"]["run"] is False
    retention = report["retention"]
    assert retention["update1"]["new"]["passed"] == 27
    assert retention["update1"]["retention"]["passed"] == 12
    assert retention["update1"]["clean"]["passed"] == 29
    assert retention["update1"]["clean_raw"]["passed"] == 30
    assert retention["gate"]["clean_min"] == 29
    assert retention["gate"]["passed"] is True


def test_json_repair_objective_ties_baseline() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]

    def load(name: str) -> dict:
        data = json.loads(
            (root / "research/results" / name).read_text(encoding="utf-8"))
        return {
            "passed": data["passed"],
            "failures": [row["name"] for row in data["results"]
                         if not row["success"]],
        }

    baseline = load("authored_json_baseline_kl2.json")
    repair = load("authored_json_repair_objective.json")
    assert baseline["passed"] == 5
    assert repair["passed"] == 5
    assert baseline["failures"] == repair["failures"]


def test_json_repair_full_gate_is_rejected() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "research/results/continual_json_repair_gate.json").read_text(
            encoding="utf-8"))
    assert report["verdict"] == "rejected"
    assert report["family_gate"]["passed"] is False
    assert report["family_gate"]["repair"]["passed"] == 5
    assert report["family_gate"]["requires"] == 7
    retention = report["retention"]
    assert retention["gate"]["passed"] is True
    assert retention["update"]["new"]["passed"] == 28
    assert retention["update"]["retention"]["passed"] == 12
    assert retention["update"]["clean"]["passed"] == 29
    assert retention["update"]["clean_raw"]["passed"] == 30
