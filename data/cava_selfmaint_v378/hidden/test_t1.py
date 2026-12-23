"""Hidden tests for aisc_coverage.coverage_report OverflowError handling.

Defect: coverage_report records expected bad-spec failures per spec with an
except tuple (OSError, ValueError, TypeError, KeyError). component_coverage
converts calibration_n with int(...), so a spec carrying a non-finite JSON
number such as 1e400 raises OverflowError; that escapes the per-spec handler
and aborts the whole coverage report instead of recording one spec error.
"""
from __future__ import annotations

import sys
import types
from types import SimpleNamespace

import pytest

from atomzero import aisc_coverage
from atomzero.aisc_coverage import coverage_report


def _install_fake_aisc(monkeypatch, load_spec):
    package = types.ModuleType("aisc")
    module = types.ModuleType("aisc.spec")
    module.load_spec = load_spec
    package.spec = module
    monkeypatch.setitem(sys.modules, "aisc", package)
    monkeypatch.setitem(sys.modules, "aisc.spec", module)


def _definition(name="Demo", calibration_n=0, evidence="", verified=True,
                reversible=True):
    component = SimpleNamespace(
        name="Reader",
        kind="model",
        contract=SimpleNamespace(
            evidence=evidence, verified=verified,
            calibration_n=calibration_n),
        reversible=reversible,
    )
    return SimpleNamespace(
        source="spec.toml",
        name=name,
        version="0.1",
        composition=SimpleNamespace(components=(component,)),
        to_dict=lambda: {"topology": "sequential", "context_tokens": 42},
    )


def test_inf_calibration_count_recorded_as_spec_error(monkeypatch, tmp_path):
    _install_fake_aisc(
        monkeypatch, lambda path: _definition(calibration_n=float("inf")))
    report = coverage_report(["bad.toml"], project_root=tmp_path)
    assert report["ok"] is False
    assert report["summary"] == {
        "specs": 1,
        "ok": 0,
        "errors": 1,
        "specs_with_missing_evidence": 0,
        "specs_with_unverified_components": 0,
    }
    entry = report["specs"][0]
    assert entry["ok"] is False
    assert entry["name"] is None
    assert entry["summary"] == {}
    assert entry["error"].startswith("OverflowError:")


def test_negative_inf_calibration_count_recorded_as_spec_error(
        monkeypatch, tmp_path):
    _install_fake_aisc(
        monkeypatch, lambda path: _definition(calibration_n=float("-inf")))
    report = coverage_report(["bad.toml"], project_root=tmp_path)
    assert report["ok"] is False
    assert report["summary"]["errors"] == 1
    entry = report["specs"][0]
    assert entry["ok"] is False
    assert entry["name"] is None
    assert entry["error"].startswith("OverflowError:")


def test_mixed_good_and_inf_specs_keep_good_entry(monkeypatch, tmp_path):
    def load_spec(path):
        if str(path).endswith("bad.toml"):
            return _definition(name="Bad", calibration_n=float("inf"))
        return _definition(name="Good", calibration_n=10)

    _install_fake_aisc(monkeypatch, load_spec)
    report = coverage_report(
        ["bad.toml", "good.toml"], project_root=tmp_path)
    assert report["ok"] is False
    assert report["summary"]["specs"] == 2
    assert report["summary"]["ok"] == 1
    assert report["summary"]["errors"] == 1
    assert len(report["specs"]) == 2
    assert report["specs"][0]["error"].startswith("OverflowError:")
    assert report["specs"][1]["ok"] is True
    assert report["specs"][1]["name"] == "Good"


def test_inf_spec_does_not_drop_missing_evidence_aggregation(
        monkeypatch, tmp_path):
    def load_spec(path):
        if str(path).endswith("bad.toml"):
            return _definition(name="Bad", calibration_n=float("inf"))
        return _definition(
            name="Missing", calibration_n=10,
            evidence="tests/test_missing.py", verified=True)

    _install_fake_aisc(monkeypatch, load_spec)
    report = coverage_report(
        ["bad.toml", "missing.toml"], project_root=tmp_path)
    assert report["summary"]["specs"] == 2
    assert report["summary"]["errors"] == 1
    assert report["summary"]["specs_with_missing_evidence"] == 1
    assert report["specs"][0]["error"].startswith("OverflowError:")
    assert report["specs"][1]["summary"]["missing_evidence_files"] == [
        "tests/test_missing.py"]


def test_control_value_error_bad_spec_still_reported(monkeypatch, tmp_path):
    def bad_load_spec(path):
        raise ValueError("bad spec")

    _install_fake_aisc(monkeypatch, bad_load_spec)
    report = coverage_report(["broken.toml"], project_root=tmp_path)
    assert report["ok"] is False
    assert report["summary"]["errors"] == 1
    assert report["specs"][0]["error"].startswith("ValueError:")


def test_control_unexpected_runtime_error_still_propagates(
        monkeypatch, tmp_path):
    _install_fake_aisc(monkeypatch, lambda path: object())

    def boom(definition, project_root):
        raise RuntimeError("boom")

    monkeypatch.setattr(aisc_coverage, "spec_coverage", boom)
    with pytest.raises(RuntimeError, match="boom"):
        coverage_report(["spec.toml"], project_root=tmp_path)


def test_control_valid_coverage_is_ok(monkeypatch, tmp_path):
    _install_fake_aisc(
        monkeypatch, lambda path: _definition(calibration_n=5))
    report = coverage_report(["good.toml"], project_root=tmp_path)
    assert report["ok"] is True
    assert report["summary"]["specs"] == 1
    assert report["summary"]["ok"] == 1
    assert report["summary"]["errors"] == 0
    assert report["specs"][0]["name"] == "Demo"


def test_control_nan_calibration_count_is_value_error_entry(
        monkeypatch, tmp_path):
    _install_fake_aisc(
        monkeypatch, lambda path: _definition(calibration_n=float("nan")))
    report = coverage_report(["nan.toml"], project_root=tmp_path)
    assert report["ok"] is False
    assert report["summary"]["errors"] == 1
    assert report["specs"][0]["error"].startswith("ValueError:")
