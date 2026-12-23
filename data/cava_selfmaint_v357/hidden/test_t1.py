"""Hidden tests for citation_gate.CitationGate.filter huge-int score overflow.

Defect: filter() converts each rerank_score with float(value) and catches only
TypeError and ValueError. An oversized integer score such as 10**400 raises
OverflowError instead of being treated like any other invalid score (None),
so the gate crashes rather than keeping the un-scored hit.
"""
from __future__ import annotations

import json
import math

from atomzero.citation_gate import CitationGate


def _gate(threshold=0.5, mode="enforce"):
    return CitationGate(
        threshold=threshold,
        calibration={"x_thresholds": [0.0, 1.0],
                     "y_thresholds": [0.0, 1.0]},
        mode=mode, env={})


def _hit(hit_id, score, include_score=True):
    hit = {
        "id": hit_id,
        "source": "law.txt",
        "title": "Notes",
        "chunk": "The capital of France is Paris.",
        "kind": "document",
        "verified": True,
    }
    if include_score:
        hit["rerank_score"] = score
    return hit


def test_filter_all_huge_int_scores_keeps_hits_without_applying_gate():
    hits = [_hit("pos", 10 ** 400), _hit("neg", -(10 ** 400))]
    accepted, meta = _gate().filter(hits)
    assert [hit["id"] for hit in accepted] == ["pos", "neg"]
    assert meta["applied"] is False
    assert meta["reason"] == "no_rerank_scores"
    assert meta["accepted"] == 2
    assert meta["dropped"] == 0
    assert all("citation_probability" not in hit for hit in accepted)


def test_filter_mixed_huge_int_and_valid_scores_keeps_unscored_hit():
    hits = [_hit("high", 0.9), _hit("huge", 10 ** 400),
            _hit("low", 0.1)]
    accepted, meta = _gate().filter(hits)
    assert [hit["id"] for hit in accepted] == ["high", "huge"]
    assert meta["applied"] is True
    assert meta["accepted"] == 2
    assert meta["dropped"] == 1
    assert meta["max_probability"] == 0.9
    assert accepted[0]["citation_probability"] == 0.9
    assert "citation_probability" not in accepted[1]


def test_filter_huge_int_score_from_json_payload():
    hit = json.loads(
        '{"id": "huge", "chunk": "Paris.", "rerank_score": '
        + "9" * 400 + "}")
    assert isinstance(hit["rerank_score"], int)
    accepted, meta = _gate().filter([hit])
    assert [item["id"] for item in accepted] == ["huge"]
    assert meta["reason"] == "no_rerank_scores"
    assert meta["applied"] is False


def test_filter_huge_int_score_in_shadow_mode():
    hits = [_hit("high", 0.9), _hit("huge", 10 ** 400),
            _hit("low", 0.1)]
    accepted, meta = _gate(mode="shadow").filter(hits)
    assert [hit["id"] for hit in accepted] == ["high", "huge", "low"]
    assert meta["shadow"] is True
    assert meta["would_drop"] == 1
    assert meta["accepted"] == 3
    assert "citation_probability" not in accepted[1]
    assert accepted[0]["citation_probability"] == 0.9


def test_control_invalid_string_scores_still_kept():
    hits = [_hit("bad", "not-a-number")]
    accepted, meta = _gate().filter(hits)
    assert [hit["id"] for hit in accepted] == ["bad"]
    assert meta["reason"] == "no_rerank_scores"
    assert meta["applied"] is False


def test_control_nan_and_inf_scores_still_kept():
    hits = [_hit("nan", float("nan")), _hit("inf", float("inf")),
            _hit("ninf", float("-inf"))]
    accepted, meta = _gate().filter(hits)
    assert [hit["id"] for hit in accepted] == ["nan", "inf", "ninf"]
    assert meta["reason"] == "no_rerank_scores"
    assert meta["applied"] is False


def test_control_valid_scores_filtering_unchanged():
    hits = [_hit("high", 0.9), _hit("low", 0.1)]
    accepted, meta = _gate().filter(hits)
    assert [hit["id"] for hit in accepted] == ["high"]
    assert accepted[0]["citation_probability"] == 0.9
    assert meta["applied"] is True
    assert meta["accepted"] == 1
    assert meta["dropped"] == 1
    assert meta["max_probability"] == 0.9


def test_control_probability_huge_int_still_returns_zero():
    assert _gate().probability(10 ** 400) == 0.0
    assert math.isfinite(_gate().probability(0.5))


def test_control_disabled_gate_ignores_huge_scores():
    hits = [_hit("huge", 10 ** 400)]
    accepted, meta = _gate(mode="off").filter(hits)
    assert accepted == hits
    assert meta["applied"] is False
    assert meta["reason"] == "disabled"


def test_control_empty_hits_and_missing_scores_metadata():
    accepted, meta = _gate().filter([])
    assert accepted == []
    assert meta["reason"] == "no_candidates"
    hits = [_hit("plain", None, include_score=False)]
    accepted, meta = _gate().filter(hits)
    assert [hit["id"] for hit in accepted] == ["plain"]
    assert meta["reason"] == "no_rerank_scores"
