import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.plan_audit import load_session_plan_runs


def _write(path, runs):
    path.write_text(json.dumps({"plan_runs": runs}), encoding="utf-8")


def test_the_limit_counts_valid_runs(tmp_path):
    path = tmp_path / "memory.json"
    _write(path, [{"status": "ok"}, "corrupt"])
    assert load_session_plan_runs(path, 1) == [{"status": "ok"}]


def test_valid_runs_are_still_limited(tmp_path):
    path = tmp_path / "memory.json"
    _write(path, [{"status": "a"}, {"status": "b"}])
    assert [run["status"] for run in load_session_plan_runs(path, 1)] == ["b"]
