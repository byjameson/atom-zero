import copy
import json
import sys
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.adapter_candidates import promote_candidate


def _candidate():
    return {"metadata": {"candidate_id": "cand-v22",
                         "family_separation": True}}


def _gate():
    return {
        "status": "pass",
        "ok": True,
        "promotable": True,
        "reasons": [
            "content_loss_improved",
            "content_ppl_not_worse",
            "exact_match_ok",
            "key_copy_ok",
        ],
    }


def _paths(tmp_path, name="adapter"):
    adapter = tmp_path / name
    adapter.mkdir()
    (adapter / "adapter.pt").write_bytes(b"adapter-bytes")
    return adapter, tmp_path / f"{name}_active.json"


def test_datetime_now_is_serialized_string(tmp_path):
    adapter, active = _paths(tmp_path)
    record = promote_candidate(
        _candidate(), _gate(), adapter, active,
        now=datetime(2026, 12, 15, 10, 0))
    assert record["promoted_at"] == "2026-12-15T10:00:00Z"
    saved = json.loads(active.read_text(encoding="utf-8"))
    assert saved["promoted_at"] == "2026-12-15T10:00:00Z"
    assert saved["path"] == str(adapter)


def test_string_and_none_now_are_strings(tmp_path):
    adapter, active = _paths(tmp_path, "a")
    exact = promote_candidate(
        _candidate(), _gate(), adapter, active,
        now="2026-12-15T10:00:00Z")
    assert exact["promoted_at"] == "2026-12-15T10:00:00Z"
    adapter2, active2 = _paths(tmp_path, "b")
    default = promote_candidate(
        _candidate(), _gate(), adapter2, active2, now=None)
    assert isinstance(default["promoted_at"], str)
    assert len(default["promoted_at"]) == 20
    assert default["promoted_at"].endswith("Z")
    saved = json.loads(active2.read_text(encoding="utf-8"))
    assert saved["promoted_at"] == default["promoted_at"]


def test_purity_and_record_keys(tmp_path):
    adapter, active = _paths(tmp_path)
    candidate, gate = _candidate(), _gate()
    before_candidate = copy.deepcopy(candidate)
    before_gate = copy.deepcopy(gate)
    record = promote_candidate(
        candidate, gate, adapter, active,
        now="2026-12-15T10:00:00Z")
    assert candidate == before_candidate
    assert gate == before_gate
    assert record["candidate_id"] == "cand-v22"
    assert record["gate_status"] == "pass"
    assert record["weights_changed"] is False
    assert record["auto_apply"] is False
    assert record["previous"] == ""


def test_failing_gate_writes_nothing(tmp_path):
    adapter, active = _paths(tmp_path)
    gate = _gate()
    gate["status"] = "fail"
    try:
        promote_candidate(_candidate(), gate, adapter, active,
                          now="2026-12-15T10:00:00Z")
    except ValueError as exc:
        assert "passing gate" in str(exc)
    else:
        raise AssertionError("failing gate must raise ValueError")
    assert not active.exists()
