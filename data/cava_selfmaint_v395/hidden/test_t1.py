"""Hidden tests for audit.run_audit OverflowError handling.

Defect: run_audit() records expected bad-spec failures per spec with the except
tuple (OSError, ValueError, TypeError, KeyError). A spec carrying a non-finite
number can raise OverflowError while loading or auditing it; that escapes the
per-spec handler and aborts the whole audit instead of recording one failed
spec entry. The sibling aisc_coverage.coverage_report() already treats
OverflowError as an expected per-spec failure.
"""
from __future__ import annotations

import sys
import types
from types import SimpleNamespace

import pytest

from atomzero import audit
from atomzero.audit import resolve_spec_path, run_audit, summarize_results


def _install_fake_aisc(monkeypatch, load_spec):
    package = types.ModuleType("aisc")
    module = types.ModuleType("aisc.spec")
    module.load_spec = load_spec
    package.spec = module
    core = types.ModuleType("aisc.core")

    class Severity:
        CRITICAL = object()
        WARNING = object()

    core.Severity = Severity
    package.core = core
    monkeypatch.setitem(sys.modules, "aisc", package)
    monkeypatch.setitem(sys.modules, "aisc.spec", module)
    monkeypatch.setitem(sys.modules, "aisc.core", core)


def _definition(source, name="Good"):
    class System:
        def check(self, spec):
            return []

        def report(self, spec):
            return {"ok": True}

    return SimpleNamespace(
        source=source,
        name=name,
        version="0.1",
        spec=object(),
        system=System(),
        to_dict=lambda: {"name": name},
    )


def test_overflow_error_is_recorded_as_spec_error(monkeypatch):
    def bad_load_spec(path):
        raise OverflowError("cannot convert float infinity to integer")

    _install_fake_aisc(monkeypatch, bad_load_spec)
    results = run_audit(["bad.toml"])
    assert results == [{
        "source": str(resolve_spec_path("bad.toml")),
        "ok": False,
        "error": "cannot convert float infinity to integer",
    }]


def test_negative_infinity_overflow_error_recorded(monkeypatch):
    def bad_load_spec(path):
        raise OverflowError("cannot convert float -infinity to integer")

    _install_fake_aisc(monkeypatch, bad_load_spec)
    results = run_audit(["negative.toml"])
    assert len(results) == 1
    assert results[0]["ok"] is False
    assert results[0]["error"].startswith("cannot convert float -infinity")


def test_mixed_good_and_overflow_keeps_good_entry(monkeypatch):
    def load_spec(path):
        if str(path).endswith("bad.toml"):
            raise OverflowError("cannot convert float infinity to integer")
        return _definition(str(path), "Good")

    _install_fake_aisc(monkeypatch, load_spec)
    results = run_audit(["bad.toml", "good.toml"])
    assert len(results) == 2
    assert results[0]["ok"] is False
    assert results[0]["error"] == "cannot convert float infinity to integer"
    assert results[1]["ok"] is True
    assert results[1]["name"] == "Good"


def test_multiple_overflow_specs_each_recorded(monkeypatch):
    def bad_load_spec(path):
        raise OverflowError(f"overflow while reading {path.name}")

    _install_fake_aisc(monkeypatch, bad_load_spec)
    results = run_audit(["one.toml", "two.toml"])
    assert len(results) == 2
    assert [item["ok"] for item in results] == [False, False]
    assert [item["source"] for item in results] == [
        str(resolve_spec_path("one.toml")),
        str(resolve_spec_path("two.toml")),
    ]
    assert all("error" in item for item in results)


def test_summarize_results_counts_overflow_as_error(monkeypatch):
    def load_spec(path):
        if str(path).endswith("bad.toml"):
            raise OverflowError("cannot convert float infinity to integer")
        return _definition(str(path), "Good")

    _install_fake_aisc(monkeypatch, load_spec)
    summary = summarize_results(run_audit(["bad.toml", "good.toml"]))
    assert summary == {
        "total": 2,
        "passed": 1,
        "failed": 1,
        "errors": 1,
        "ok": False,
    }


def test_overflow_from_audit_definition_recorded(monkeypatch):
    _install_fake_aisc(
        monkeypatch, lambda path: _definition(str(path), "Spec"))

    def boom(*args, **kwargs):
        raise OverflowError("overflow inside checker")

    monkeypatch.setattr(audit, "audit_definition", boom)
    results = run_audit(["spec.toml"])
    assert results == [{
        "source": str(resolve_spec_path("spec.toml")),
        "ok": False,
        "error": "overflow inside checker",
    }]


def test_control_value_error_bad_spec_still_recorded(monkeypatch):
    def bad_load_spec(path):
        raise ValueError("bad spec")

    _install_fake_aisc(monkeypatch, bad_load_spec)
    results = run_audit(["broken.toml"])
    assert results == [{
        "source": str(resolve_spec_path("broken.toml")),
        "ok": False,
        "error": "bad spec",
    }]


@pytest.mark.parametrize("error", [
    OSError("disk error"),
    TypeError("bad type"),
    KeyError("missing key"),
])
def test_control_expected_errors_still_recorded(monkeypatch, error):
    def bad_load_spec(path, exc=error):
        raise exc

    _install_fake_aisc(monkeypatch, bad_load_spec)
    results = run_audit(["broken.toml"])
    assert len(results) == 1
    assert results[0]["ok"] is False
    assert "error" in results[0]


def test_control_unexpected_runtime_error_still_propagates(monkeypatch):
    def bad_load_spec(path):
        raise RuntimeError("boom")

    _install_fake_aisc(monkeypatch, bad_load_spec)
    with pytest.raises(RuntimeError, match="boom"):
        run_audit(["spec.toml"])


def test_control_valid_specs_still_ok(monkeypatch):
    def load_spec(path):
        return _definition(str(path), path.name)

    _install_fake_aisc(monkeypatch, load_spec)
    results = run_audit(["one.toml", "two.toml"])
    assert len(results) == 2
    assert [item["ok"] for item in results] == [True, True]
    assert [item["name"] for item in results] == ["one.toml", "two.toml"]


def test_control_empty_specs_returns_empty(monkeypatch):
    _install_fake_aisc(monkeypatch, lambda path: _definition(str(path)))
    assert run_audit([]) == []
