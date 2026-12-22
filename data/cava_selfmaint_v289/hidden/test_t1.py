"""Hidden tests for escalation._unit_number huge integer overflow.

Defect: _unit_number accepts int/float but calls float(value) without catching
OverflowError. A valid JSON-derived huge integer (for example 10**400) raises
OverflowError instead of the documented ValueError for an out-of-range
confidence/threshold. That leaks through decide(), CLI main(), and policy
validation instead of treating the value as malformed input.
"""
from __future__ import annotations

import io
import json
from contextlib import redirect_stderr

import pytest

from atomzero.escalation import _unit_number, decide, main

MSG = "must be a number between 0 and 1"


def task(**overrides):
    data = {"kind": "answer", "confidence": 0.9, "privacy": "public"}
    data.update(overrides)
    return data


def test_unit_number_rejects_huge_positive_int():
    with pytest.raises(ValueError, match=MSG):
        _unit_number(10**400, "confidence")


def test_unit_number_rejects_huge_negative_int():
    with pytest.raises(ValueError, match=MSG):
        _unit_number(-(10**400), "confidence")


def test_decide_rejects_huge_task_confidence():
    with pytest.raises(ValueError, match="task.confidence must be a number"):
        decide(task(confidence=10**400), policy={})


def test_decide_rejects_huge_policy_min_local_confidence():
    with pytest.raises(
            ValueError, match="policy.min_local_confidence must be a number"):
        decide(task(), policy={"min_local_confidence": 10**400})


def test_cli_huge_task_confidence_reports_input_error(tmp_path):
    path = tmp_path / "task.json"
    path.write_text(json.dumps(task(confidence=10**400)),
                    encoding="utf-8")
    err = io.StringIO()
    with redirect_stderr(err):
        code = main(["--task-json", str(path)])
    assert code == 2
    assert "task.confidence must be a number between 0 and 1" in err.getvalue()


def test_cli_huge_policy_threshold_reports_input_error(tmp_path):
    task_path = tmp_path / "task.json"
    policy_path = tmp_path / "policy.json"
    task_path.write_text(json.dumps(task()), encoding="utf-8")
    policy_path.write_text(
        json.dumps({"min_local_confidence": 10**400}), encoding="utf-8")
    err = io.StringIO()
    with redirect_stderr(err):
        code = main(["--task-json", str(task_path),
                     "--policy-json", str(policy_path)])
    assert code == 2
    assert ("policy.min_local_confidence must be a number between 0 and 1"
            in err.getvalue())


def test_control_unit_number_accepts_valid_numbers():
    assert _unit_number(0, "confidence") == 0.0
    assert _unit_number(1, "confidence") == 1.0
    assert _unit_number(0.55, "confidence") == 0.55


def test_control_unit_number_rejects_existing_invalid_shapes():
    for bad in (True, False, float("nan"), float("inf"),
                -float("inf"), -0.1, 1.5, "0.5", None):
        with pytest.raises(ValueError, match=MSG):
            _unit_number(bad, "confidence")


def test_control_decide_normal_routes_unchanged():
    local = decide(task(confidence=0.9), policy={})
    assert local["route"] == "local"
    assert local["reason_code"] == "local_confident"

    teacher = decide(
        task(confidence=0.2),
        policy={"teacher_enabled": True, "allow_external": True,
                "max_external_calls": 1})
    assert teacher["route"] == "teacher"

    refused = decide(task(privacy="secret"), policy={})
    assert refused["route"] == "refuse"
    assert refused["reason_code"] == "privacy_secret"


def test_control_cli_valid_task_still_exits_zero(tmp_path):
    path = tmp_path / "task.json"
    path.write_text(json.dumps(task()), encoding="utf-8")
    assert main(["--task-json", str(path), "--json"]) == 0
