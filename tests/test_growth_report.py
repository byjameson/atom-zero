import json

import pytest

from atomzero.growth_report import build_report, main
from atomzero.scoreboard import record_run


def _event(route="teacher", verified=True):
    return {
        "route": route,
        "reason_code": "low_confidence_or_freshness",
        "outcome": "success",
        "verified": verified,
        "growth_event": "verified_teacher" if verified else "",
        "at": "2026-11-24T12:00:00Z",
        "version": 1,
        "method": "deterministic_escalation_growth_v1",
    }


def _run(commit="aaaaaaa", passed=985, failed=0):
    runs = []
    record_run(
        runs, commit=commit, tests_passed=passed, tests_failed=failed,
        benchmark_passed=17, benchmark_total=17,
        aisc_passed=22, aisc_total=24, now="2026-11-24T12:00:00Z")
    return runs[0]


def test_report_combines_sources():
    report = build_report(
        escalation_ledger=[_event()],
        scoreboard=[_run()],
        self_code_diff={"ok": True, "summary": {
            "resolved": 2, "introduced": 0, "persisting": 1,
            "new_high": 0, "new_medium": 0}})
    assert report["ok"] is True
    assert report["reasons"] == []
    assert report["capability"]["verified_teacher_answers"] == 1
    assert report["capability"]["adapter_candidates"] == 1
    assert report["capability"]["tests_passed"] == 985
    assert report["capability"]["code_findings_resolved"] == 2
    assert report["self_code"]["resolved"] == 2
    assert report["parameter_growth"] == 0
    assert report["parameter_growth_state"] == "unchanged"


def test_no_scoreboard_blocks():
    report = build_report(escalation_ledger=[])
    assert report["ok"] is False
    assert "no_scoreboard" in report["reasons"]
    assert report["scoreboard"]["latest"] is None


def test_failed_tests_block():
    report = build_report(scoreboard=[_run(failed=2)])
    assert report["ok"] is False
    assert "tests_failed" in report["reasons"]


def test_self_code_regression_blocks():
    report = build_report(
        scoreboard=[_run()],
        self_code_diff={"ok": False, "summary": {
            "resolved": 0, "introduced": 1, "persisting": 0,
            "new_high": 0, "new_medium": 1}})
    assert report["ok"] is False
    assert "self_code_regression" in report["reasons"]
    assert report["self_code"]["new_medium"] == 1


def test_verification_ledger_is_counted():
    report = build_report(
        scoreboard=[_run()],
        verification_ledger=[
            {"verified": True, "promotable": True},
            {"verified": False, "promotable": False},
            {"verified": True, "promotable": False},
        ])
    assert report["verification"] == {
        "total": 3, "verified": 2, "promotable": 1}
    assert report["capability"]["verified_teacher_notes"] == 2
    assert report["capability"]["promotable_teacher_notes"] == 1


def test_adapter_ledger_is_counted():
    event = {
        "candidate_id": "ad-1", "train_examples": 8, "eval_examples": 2,
        "status": "pass", "promotable": True, "loss_delta": -0.1,
        "ppl_ratio": 0.95, "method": "content_free_adapter_candidate_event_v1",
    }
    report = build_report(
        scoreboard=[_run()], adapter_ledger=[event, dict(event, status="fail",
                                                         promotable=False)])
    assert report["adapter"]["total"] == 2
    assert report["adapter"]["pass"] == 1
    assert report["adapter"]["fail"] == 1
    assert report["capability"]["adapter_candidate_exports"] == 2
    assert report["capability"]["adapter_gate_passed"] == 1
    assert report["capability"]["adapter_promotable"] == 1
    assert report["capability"]["adapter_train_examples"] == 16
    assert report["capability"]["adapter_eval_examples"] == 4


def test_invalid_inputs_raise():
    with pytest.raises(ValueError):
        build_report(escalation_ledger={})
    with pytest.raises(ValueError):
        build_report(scoreboard={})
    with pytest.raises(ValueError):
        build_report(verification_ledger={})
    with pytest.raises(ValueError):
        build_report(verification_ledger=["bad"])
    with pytest.raises(ValueError):
        build_report(adapter_ledger={})
    with pytest.raises(ValueError):
        build_report(adapter_ledger=[{"status": "pass", "text": "secret"}])
    with pytest.raises(ValueError):
        build_report(self_code_diff=[])


def test_cli_json_and_exit(tmp_path, capsys):
    scoreboard = tmp_path / "scoreboard.jsonl"
    scoreboard.write_text(json.dumps(_run()) + "\n", encoding="utf-8")
    assert main(["--scoreboard-jsonl", str(scoreboard), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["capability"]["tests_passed"] == 985
    assert payload["weights_changed"] is False

    scoreboard.write_text(json.dumps(_run(failed=1)) + "\n", encoding="utf-8")
    assert main(["--scoreboard-jsonl", str(scoreboard)]) == 1


def test_cli_rejects_two_stdin_sources():
    assert main(["--escalation-jsonl", "-", "--scoreboard-jsonl", "-"]) == 2


def test_stdin_json_tolerates_a_bom(monkeypatch):
    import io

    from atomzero.growth_report import main

    payload = '{"ok": true}'
    monkeypatch.setattr("sys.stdin", io.StringIO("\ufeff" + payload))
    first = main(["--self-code-diff-json", "-"])
    monkeypatch.setattr("sys.stdin", io.StringIO(payload))
    assert main(["--self-code-diff-json", "-"]) == first


def test_self_code_summary_counts_are_validated(monkeypatch):
    import io

    from atomzero.growth_report import main

    for payload in ('{"summary": {"resolved": [2]}}',
                    '{"summary": {"resolved": -3}}',
                    '{"summary": {"resolved": true}}'):
        monkeypatch.setattr("sys.stdin", io.StringIO(payload))
        assert main(["--self-code-diff-json", "-"]) == 2


"""Hidden tests for growth_report._load_jsonl line splitting."""

import io

import pytest

from atomzero.growth_report import _load_jsonl


@pytest.mark.parametrize("sep", ["\u2028", "\u2029", "\u0085"])
def test_load_jsonl_preserves_unicode_line_separators(tmp_path, sep):
    path = tmp_path / "line.jsonl"
    payload = {"note": "left" + sep + "right", "n": 1}
    path.write_text(
        '{"note": "left' + sep + 'right", "n": 1}\n',
        encoding="utf-8")
    assert _load_jsonl(str(path)) == [payload]


def test_load_jsonl_stdin_preserves_bom_and_unicode_separator(monkeypatch):
    monkeypatch.setattr(
        "sys.stdin", io.StringIO('\ufeff{"note": "a\u2028b"}\n'))
    assert _load_jsonl("-") == [{"note": "a\u2028b"}]


def test_control_normal_and_crlf_jsonl_still_load(tmp_path):
    path = tmp_path / "normal.jsonl"
    path.write_bytes(
        b'{"a": 1}\r\n\r\n{"b": 2}\n')
    assert _load_jsonl(str(path)) == [{"a": 1}, {"b": 2}]
    empty = tmp_path / "empty.jsonl"
    empty.write_text("\n  \n", encoding="utf-8")
    assert _load_jsonl(str(empty)) == []


def test_control_invalid_json_and_non_object_rejected(tmp_path):
    bad = tmp_path / "bad.jsonl"
    bad.write_text('{"a": 1}\nnot-json\n', encoding="utf-8")
    with pytest.raises(ValueError, match="invalid JSON"):
        _load_jsonl(str(bad))
    bad.write_text('{"a": 1}\n[1, 2]\n', encoding="utf-8")
    with pytest.raises(ValueError, match="must be a JSON object"):
        _load_jsonl(str(bad))
