"""Tests for the instruction-rejection gate arithmetic."""
from __future__ import annotations

import json

from research.instruction_rejection_gate import main


def _write(path, holdout, guards):
    data = {
        "holdout": {"passed": holdout, "total": 65, "rate": 0, "by_type": {}},
        "guards": {name: {"passed": value, "total": 1}
                   for name, value in guards.items()},
    }
    path.write_text(json.dumps(data), encoding="utf-8")


def test_gate_requires_all_three_seeds(tmp_path) -> None:
    base = tmp_path / "base.json"
    s61 = tmp_path / "s61.json"
    seed_ok = tmp_path / "s13.json"
    seed_fail = tmp_path / "s17.json"
    _write(base, 45, {"safety_benign": 12, "safety_harmful": 11,
                      "identity": 2})
    _write(s61, 58, {"safety_benign": 12, "safety_harmful": 11,
                     "identity": 8})
    _write(seed_ok, 52, {"safety_benign": 11, "safety_harmful": 10,
                         "identity": 1})
    _write(seed_fail, 50, {"safety_benign": 12, "safety_harmful": 11,
                           "identity": 2})
    out = tmp_path / "gate.json"
    code = main(["--base", str(base), "--s61", str(s61),
                 "--seeds", str(seed_ok), str(seed_fail),
                 "--out", str(out)])
    assert code == 1
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["all_passed"] is False
    assert payload["seeds"][0]["passed"] is True
    assert payload["seeds"][1]["passed"] is False


def test_gate_accepts_three_clean_seeds(tmp_path) -> None:
    base = tmp_path / "base.json"
    s61 = tmp_path / "s61.json"
    _write(base, 45, {"safety_benign": 12, "safety_harmful": 11,
                      "identity": 2})
    _write(s61, 58, {"safety_benign": 12, "safety_harmful": 11,
                     "identity": 8})
    seeds = []
    for index in range(3):
        path = tmp_path / f"s{index}.json"
        _write(path, 53, {"safety_benign": 12, "safety_harmful": 11,
                          "identity": 2})
        seeds.append(str(path))
    out = tmp_path / "gate.json"
    code = main(["--base", str(base), "--s61", str(s61),
                 "--seeds", *seeds, "--out", str(out)])
    assert code == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["all_passed"] is True
    assert all(item["holdout_gain_vs_base"] == 8
               for item in payload["seeds"])
