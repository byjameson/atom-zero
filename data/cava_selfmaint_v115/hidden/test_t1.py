import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.evaluation import archive_report, verify_archive


def _entry():
    return archive_report({
        "ok": True,
        "summary": {"total": 1, "passed": 1, "failed": 0,
                    "manual_required": 0},
        "method": "allowlisted_evaluation_gate_v1",
        "checks": [{
            "name": "claims", "kind": "pytest",
            "target": "tests/test_claims.py", "ok": True,
            "status": "pass", "duration_ms": 10,
        }],
    })


def test_nested_forbidden_keys_are_rejected():
    entry = _entry()
    entry["checks"][0]["output"] = "private output"
    entry["checks"][0]["meta"] = {"content": "secret content"}
    result = verify_archive([entry])
    assert result["ok"] is False
    assert result["entries"] == 1
    errors = "\n".join(result["errors"])
    assert "output" in errors
    assert "content" in errors


def test_valid_entry_and_top_level_forbidden_key_unchanged():
    valid = _entry()
    report = verify_archive([valid])
    assert report["ok"] is True
    assert report["entries"] == 1
    assert report["errors"] == []

    top_level = dict(valid)
    top_level["output"] = "leak"
    rejected = verify_archive([top_level])
    assert rejected["ok"] is False
    assert any("output" in error for error in rejected["errors"])
