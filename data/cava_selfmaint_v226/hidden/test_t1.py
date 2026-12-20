"""Hidden tests for adapter_candidates.promote_candidate gate thresholds."""
from __future__ import annotations

import pytest

from atomzero.adapter_candidates import promote_candidate


def _v226_gate(**overrides):
    data = {
        "status": "pass",
        "ok": True,
        "promotable": True,
        "candidate_id": "ad-1",
        "min_exact_match": 0.5,
        "adapter_exact_match": 0.75,
        "min_key_copy_rate": 0.5,
        "adapter_key_copy_rate": 0.75,
        "reasons": [
            "content_loss_improved",
            "content_ppl_not_worse",
            "exact_match_ok",
            "key_copy_ok",
        ],
    }
    data.update(overrides)
    return data


def _v226_adapter(tmp_path):
    adapter = tmp_path / "adapter"
    adapter.mkdir()
    (adapter / "adapter.pt").write_bytes(b"fake")
    return adapter


@pytest.mark.parametrize(("overrides"), [
    {"adapter_exact_match": float("nan")},
    {"adapter_exact_match": float("inf")},
    {"adapter_exact_match": 1.5},
    {"min_exact_match": float("nan")},
    {"adapter_key_copy_rate": 0.1},
    {"adapter_key_copy_rate": float("nan")},
    {"adapter_key_copy_rate": float("inf")},
    {"min_key_copy_rate": float("nan")},
])
def test_promote_rejects_non_finite_or_below_threshold_rates(
        tmp_path, overrides):
    adapter = _v226_adapter(tmp_path)
    target = tmp_path / "active.json"
    candidate = {"candidate_id": "ad-1", "family_separation": True}
    with pytest.raises(ValueError):
        promote_candidate(
            candidate, _v226_gate(**overrides), adapter, target)
    assert not target.exists()


def test_promote_rejects_missing_key_copy_rate_when_threshold_set(tmp_path):
    adapter = _v226_adapter(tmp_path)
    target = tmp_path / "active.json"
    gate = _v226_gate()
    gate.pop("adapter_key_copy_rate")
    candidate = {"candidate_id": "ad-1", "family_separation": True}
    with pytest.raises(ValueError):
        promote_candidate(candidate, gate, adapter, target)
    assert not target.exists()


def test_control_valid_gate_and_boundary_rates_promote(tmp_path):
    adapter = _v226_adapter(tmp_path)
    target = tmp_path / "active.json"
    gate = _v226_gate(adapter_exact_match=0.5,
                      adapter_key_copy_rate=0.5)
    candidate = {"candidate_id": "ad-1", "family_separation": True}
    record = promote_candidate(candidate, gate, adapter, target)
    assert record["candidate_id"] == "ad-1"
    assert record["promotable"] is True
    assert record["weights_changed"] is False
    assert target.is_file()


def test_control_optional_thresholds_unchanged(tmp_path):
    adapter = _v226_adapter(tmp_path)
    target = tmp_path / "active.json"
    gate = _v226_gate()
    gate.pop("min_exact_match")
    gate.pop("adapter_exact_match")
    gate.pop("min_key_copy_rate")
    gate.pop("adapter_key_copy_rate")
    candidate = {"candidate_id": "ad-1", "family_separation": True}
    record = promote_candidate(candidate, gate, adapter, target)
    assert record["promotable"] is True
    assert target.is_file()


def test_control_below_exact_threshold_and_missing_exact_still_rejected(
        tmp_path):
    adapter = _v226_adapter(tmp_path)
    candidate = {"candidate_id": "ad-1", "family_separation": True}
    target = tmp_path / "active.json"
    with pytest.raises(ValueError, match="below min_exact_match"):
        promote_candidate(
            candidate, _v226_gate(adapter_exact_match=0.25),
            adapter, target)
    assert not target.exists()
    gate = _v226_gate()
    gate.pop("adapter_exact_match")
    with pytest.raises(ValueError):
        promote_candidate(candidate, gate, adapter, target)
    assert not target.exists()


def test_control_gate_status_reasons_and_family_separation_unchanged(
        tmp_path):
    adapter = _v226_adapter(tmp_path)
    candidate = {"candidate_id": "ad-1", "family_separation": True}
    target = tmp_path / "active.json"
    for overrides in (
            {"status": "fail"},
            {"promotable": False},
            {"reasons": ["content_loss_improved"]},
            {"candidate_id": "ad-other"}):
        with pytest.raises(ValueError):
            promote_candidate(
                candidate, _v226_gate(**overrides), adapter, target)
    no_family = {"candidate_id": "ad-1", "family_separation": False}
    with pytest.raises(ValueError):
        promote_candidate(no_family, _v226_gate(), adapter, target)
    assert not target.exists()
