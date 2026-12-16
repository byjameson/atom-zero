import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.self_code_diff import compare_reports


def test_missing_line_is_reported_as_zero_not_crash():
    before = {"findings": [{
        "finding_id": "sc-1",
        "kind": "broad_exception",
        "severity": "medium",
        "path": "src/atomzero/mod.py",
        "message": "broad",
    }]}
    after = {"findings": []}
    result = compare_reports(before, after)
    assert [item["finding_id"] for item in result["resolved"]] == ["sc-1"]
    assert result["resolved"][0]["line"] == 0
    assert result["summary"]["resolved"] == 1
    assert result["ok"] is True


def test_missing_line_defaults_to_zero_in_introduced_and_persisting():
    before = {"findings": [
        {"finding_id": "sc-1", "kind": "broad_exception",
         "severity": "low", "path": "a.py", "message": "first"},
        {"finding_id": "sc-2", "kind": "todo_marker",
         "severity": "low", "path": "b.py", "message": "second"},
    ]}
    after = {"findings": [
        {"finding_id": "sc-1", "kind": "broad_exception",
         "severity": "low", "path": "a.py", "message": "first"},
        {"finding_id": "sc-3", "kind": "todo_marker",
         "severity": "low", "path": "c.py", "message": "third"},
    ]}
    result = compare_reports(before, after)
    assert result["summary"]["resolved"] == 1
    assert result["summary"]["introduced"] == 1
    assert result["summary"]["persisting"] == 1
    assert result["resolved"][0]["line"] == 0
    assert result["introduced"][0]["line"] == 0
    assert result["persisting"][0]["line"] == 0
    assert result["ok"] is True


def test_explicit_lines_and_invalid_line_validation_unchanged():
    before = {"findings": [
        {"finding_id": "sc-1", "kind": "broad_exception",
         "severity": "medium", "path": "src/atomzero/mod.py",
         "line": 10, "message": "first"},
        {"finding_id": "sc-2", "kind": "broad_exception",
         "severity": "medium", "path": "src/atomzero/mod.py",
         "line": 20, "message": "second"},
    ]}
    after = {"findings": [
        {"finding_id": "sc-2", "kind": "broad_exception",
         "severity": "medium", "path": "src/atomzero/mod.py",
         "line": 22, "message": "second"},
        {"finding_id": "sc-3", "kind": "broad_exception",
         "severity": "high", "path": "src/atomzero/mod.py",
         "line": 30, "message": "third"},
    ]}
    result = compare_reports(before, after)
    assert [item["finding_id"] for item in result["resolved"]] == ["sc-1"]
    assert [item["finding_id"] for item in result["introduced"]] == ["sc-3"]
    assert [item["finding_id"] for item in result["persisting"]] == ["sc-2"]
    assert result["resolved"][0]["line"] == 10
    assert result["introduced"][0]["line"] == 30
    assert result["persisting"][0]["line"] == 22
    assert result["ok"] is False
    with pytest.raises(ValueError):
        compare_reports(
            {"findings": []},
            {"findings": [{"kind": "x", "path": "a.py",
                           "message": "m", "line": None}]})
