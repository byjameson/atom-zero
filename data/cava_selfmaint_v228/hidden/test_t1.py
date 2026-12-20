"""Hidden tests for escalation._event_fields integer version validation."""
from __future__ import annotations

import pytest

from atomzero.escalation import (
    decide, main, record_escalation, summarize_growth)


def _v226_event(version=1):
    return {
        "version": version,
        "at": "2026-11-24T12:00:00Z",
        "route": "local",
        "reason_code": "local_confident",
        "outcome": "success",
        "verified": False,
    }


def test_summarize_growth_rejects_float_version():
    with pytest.raises(ValueError):
        summarize_growth([_v226_event(version=1.0)])


def test_record_escalation_rejects_float_version_existing_ledger():
    ledger = [_v226_event(version=1.0)]
    decision = decide(
        {"kind": "answer", "confidence": 0.9, "privacy": "public"},
        policy={})
    with pytest.raises(ValueError):
        record_escalation(ledger, decision, outcome="success")
    assert len(ledger) == 1


def test_cli_summary_rejects_float_version(tmp_path, capsys):
    import json

    path = tmp_path / "ledger.json"
    path.write_text(json.dumps([_v226_event(version=1.0)]),
                    encoding="utf-8")
    code = main(["--summary-json", str(path)])
    assert code == 2
    assert "version must be 1" in capsys.readouterr().err


def test_control_valid_integer_version_works():
    summary = summarize_growth([_v226_event(version=1)])
    assert summary["total"] == 1
    assert summary["routes"]["local"] == 1
    assert summary["last_at"] == "2026-11-24T12:00:00Z"

    ledger = [_v226_event(version=1)]
    decision = decide(
        {"kind": "answer", "confidence": 0.9, "privacy": "public"},
        policy={})
    event = record_escalation(ledger, decision, outcome="success")
    assert event["version"] == 1
    assert len(ledger) == 2


def test_control_bool_and_out_of_range_versions_still_rejected():
    for version in (True, 2, "1"):
        with pytest.raises(ValueError):
            summarize_growth([_v226_event(version=version)])


def test_control_growth_rules_and_content_keys_unchanged():
    ledger = []
    teacher_decision = decide(
        {"kind": "answer", "confidence": 0.2, "privacy": "public"},
        policy={"teacher_enabled": True, "allow_external": True,
                "max_external_calls": 2})
    record_escalation(
        ledger, teacher_decision, outcome="success", verified=True)
    summary = summarize_growth(ledger)
    assert summary["verified_teacher_answers"] == 1
    assert summary["adapter_candidates"] == 1
    with pytest.raises(ValueError):
        summarize_growth([{**_v226_event(), "query": "secret"}])
    with pytest.raises(ValueError):
        summarize_growth([{**_v226_event(), "outcome": "wrong"}])


def test_control_cli_valid_summary_exits_zero(tmp_path, capsys):
    import json

    path = tmp_path / "ledger.json"
    path.write_text(json.dumps([_v226_event(version=1)]),
                    encoding="utf-8")
    assert main(["--summary-json", str(path)]) == 0
    assert "deterministic_escalation_growth_v1" in capsys.readouterr().out
