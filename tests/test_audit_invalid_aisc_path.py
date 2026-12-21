"""Hidden tests for audit.main invalid --aisc-path handling."""
from __future__ import annotations

import json

import pytest

from atomzero import aisc_coverage, audit


def _run(argv):
    try:
        return audit.main(argv)
    except SystemExit as exc:
        return ("system_exit", exc.code)


def _missing(tmp_path):
    return tmp_path / "missing-aisc-checkout"


def test_main_invalid_aisc_path_returns_two(tmp_path, capsys):
    rc = _run(["--aisc-path", str(_missing(tmp_path)), "spec.toml"])
    assert rc == 2
    assert "AISC package not found" in capsys.readouterr().err


def test_main_invalid_aisc_path_json_returns_two(tmp_path, capsys):
    rc = _run(["--aisc-path", str(_missing(tmp_path)), "--json",
               "spec.toml"])
    assert rc == 2
    assert "AISC package not found" in capsys.readouterr().err


def test_main_coverage_invalid_aisc_path_returns_two(tmp_path, capsys):
    rc = _run(["--aisc-path", str(_missing(tmp_path)), "--coverage",
               "spec.toml"])
    assert rc == 2
    assert "AISC package not found" in capsys.readouterr().err


def test_main_coverage_json_invalid_aisc_path_returns_two(tmp_path, capsys):
    rc = _run(["--aisc-path", str(_missing(tmp_path)), "--coverage",
               "--json", "spec.toml"])
    assert rc == 2
    assert "AISC package not found" in capsys.readouterr().err


def test_control_resolve_missing_still_raises_systemexit(tmp_path):
    with pytest.raises(SystemExit):
        audit.resolve_aisc_path(str(_missing(tmp_path)))


def test_control_resolve_valid_checkout_locations(tmp_path):
    nested = tmp_path / "ai-systems-algebra"
    (nested / "aisc").mkdir(parents=True)
    assert audit.resolve_aisc_path(str(tmp_path)) == nested
    direct = tmp_path / "direct"
    (direct / "aisc").mkdir(parents=True)
    assert audit.resolve_aisc_path(str(direct)) == direct


def test_control_runtime_error_returns_two(monkeypatch, capsys):
    def boom(*args, **kwargs):
        raise RuntimeError("AISC is not installed.")

    monkeypatch.setattr(audit, "run_audit", boom)
    assert _run(["spec.toml"]) == 2
    assert "AISC is not installed" in capsys.readouterr().err


def test_control_summary_success_returns_zero(monkeypatch, capsys):
    monkeypatch.setattr(audit, "run_audit", lambda *a, **k: [{"ok": True}])
    assert _run(["spec.toml", "--summary", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload == {
        "total": 1, "passed": 1, "failed": 0, "errors": 0, "ok": True}


def test_control_summary_failure_returns_one(monkeypatch, capsys):
    monkeypatch.setattr(
        audit, "run_audit",
        lambda *a, **k: [{"ok": False, "error": "bad"}])
    assert _run(["spec.toml", "--summary", "--json"]) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["errors"] == 1 and payload["ok"] is False


def test_control_coverage_valid_report_returns_zero(monkeypatch, capsys):
    monkeypatch.setattr(
        aisc_coverage, "coverage_report",
        lambda specs, aisc_path="": {"ok": True, "specs": [], "summary": {}})
    assert _run(["spec.toml", "--coverage", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
