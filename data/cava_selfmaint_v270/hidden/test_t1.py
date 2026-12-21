"""Hidden tests for self_improve._run_adapter_curriculum unreadable encodings."""
from __future__ import annotations

import json
import sys

import pytest

from atomzero.self_improve import _run_adapter_curriculum, run_loop


def _run(tmp_path, result_path, command=None):
    try:
        return _run_adapter_curriculum(
            command=command or [sys.executable, "-c", "pass"],
            repo_root=tmp_path,
            result_path=str(result_path))
    except BaseException as exc:  # noqa: BLE001
        pytest.fail(f"escaped {type(exc).__name__}: {exc}")


def test_utf16_result_bytes_are_reported_unreadable(tmp_path):
    result = tmp_path / "result.json"
    result.write_bytes(b"\xff\xfe{\x00}\x00")
    block = _run(tmp_path, result)
    assert block["status"] == "error"
    assert block["reasons"] == ["result_unreadable"]
    assert block["error"] == "curriculum result JSON could not be read"
    assert block["exact_match"] is None
    assert block["key_copy"] is None


def test_invalid_utf8_tail_is_reported_unreadable(tmp_path):
    result = tmp_path / "result.json"
    result.write_bytes(b'{"gate": {"status": "pass"}}\xff')
    block = _run(tmp_path, result)
    assert block["status"] == "error"
    assert block["reasons"] == ["result_unreadable"]
    assert block["error"] == "curriculum result JSON could not be read"


def test_utf16_encoded_valid_json_is_unreadable(tmp_path):
    result = tmp_path / "result.json"
    payload = {
        "gate": {"status": "pass", "ok": True},
        "exact_match_rate": 0.4,
        "key_copy_rate": 0.5,
    }
    result.write_bytes(json.dumps(payload).encode("utf-16"))
    block = _run(tmp_path, result)
    assert block["status"] == "error"
    assert block["reasons"] == ["result_unreadable"]
    assert block["error"] == "curriculum result JSON could not be read"


def test_run_loop_reports_unreadable_curriculum_result(tmp_path):
    result = tmp_path / "result.json"
    code = (
        "import pathlib; "
        f"pathlib.Path({str(result)!r}).write_bytes("
        "bytes([0xff, 0xfe, 0x7b]))")
    outcome = run_loop(
        signals={"adapter": {"promotable": 1, "candidates": 0}},
        allowed_files=[], checks=[], opt_in=True, approve=False,
        autonomous=True, repo_root=str(tmp_path),
        adapter_base="checkpoints/base",
        adapter_curriculum_command=[sys.executable, "-c", code],
        adapter_curriculum_result=str(result),
        adapter_curriculum_out=str(tmp_path / "adapters"),
        adapter_curriculum_active_file=str(tmp_path / "active.json"),
        adapter_curriculum_final_eval=str(tmp_path / "eval.jsonl"),
        adapter_curriculum_data_dir=str(tmp_path / "data"))
    assert outcome["status"] == "curriculum_failed"
    block = outcome["curriculum"]
    assert block["status"] == "error"
    assert block["reasons"] == ["result_unreadable"]
    assert block["error"] == "curriculum result JSON could not be read"


def test_control_missing_result_is_reported_missing(tmp_path):
    result = tmp_path / "missing.json"
    block = _run(tmp_path, result)
    assert block["status"] == "error"
    assert block["reasons"] == ["result_missing"]
    assert block["error"] == (
        "curriculum runner did not write its result JSON")


def test_control_invalid_json_is_reported_invalid(tmp_path):
    result = tmp_path / "bad.json"
    result.write_text("{not json", encoding="utf-8")
    block = _run(tmp_path, result)
    assert block["status"] == "error"
    assert block["reasons"] == ["result_invalid"]
    assert block["error"] == "curriculum result JSON is invalid"


def test_control_non_object_json_is_reported_invalid(tmp_path):
    result = tmp_path / "list.json"
    result.write_text("[]", encoding="utf-8")
    block = _run(tmp_path, result)
    assert block["status"] == "error"
    assert block["reasons"] == ["result_invalid"]
    assert block["error"] == "curriculum result JSON is not an object"


def test_control_valid_pass_result_is_parsed(tmp_path):
    result = tmp_path / "good.json"
    result.write_text(json.dumps({
        "gate": {"status": "pass", "ok": True},
        "exact_match_rate": 0.4,
        "key_copy_rate": 0.5,
        "promotion": {"requested": True, "promoted": True,
                      "reason": "promoted"},
        "prompt": "SECRET_PROMPT",
    }), encoding="utf-8")
    block = _run(tmp_path, result)
    assert block["status"] == "pass"
    assert block["gate_status"] == "pass"
    assert block["exact_match"] == 0.4
    assert block["key_copy"] == 0.5
    assert block["promotion"] == {
        "requested": True, "promoted": True, "reason": "promoted"}
    assert block["reasons"] == []
    assert "SECRET_PROMPT" not in json.dumps(block)


def test_control_failed_command_records_runner_failed(tmp_path):
    result = tmp_path / "failed.json"
    block = _run(
        tmp_path, result,
        command=[sys.executable, "-c", "raise SystemExit(3)"])
    assert block["status"] == "error"
    assert block["returncode"] == 3
    assert block["reasons"] == ["runner_failed", "result_missing"]


def test_control_threshold_floors_still_fail_low_metrics(tmp_path):
    result = tmp_path / "low.json"
    result.write_text(json.dumps({
        "gate": {"status": "pass", "ok": True},
        "exact_match_rate": 0.1,
        "key_copy_rate": 0.1,
    }), encoding="utf-8")
    block = _run(tmp_path, result)
    assert block["status"] == "fail"
    assert "exact_match_low" in block["reasons"]
    assert "key_copy_low" in block["reasons"]
