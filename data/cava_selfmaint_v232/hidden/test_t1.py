"""Hidden tests for claims.link_evidence non-finite min_coverage fallback."""
from __future__ import annotations

import pytest

from atomzero.claims import link_evidence

_HIGH_SUPPORT_HIT = {
    "source": "a.txt", "title": "A",
    "chunk": "Skyline battery hours only.",
}
_LOW_SUPPORT_HIT = {
    "source": "b.txt", "title": "B",
    "chunk": "The Skyline warranty covers five years.",
}
_CLAIM = [{"claim_id": "c1", "text": "The Skyline battery lasts 8 hours."}]


@pytest.mark.parametrize(("min_coverage", "hit", "expected_status"), [
    (float("nan"), _HIGH_SUPPORT_HIT, "supported"),
    ("nan", _HIGH_SUPPORT_HIT, "supported"),
    (float("inf"), _HIGH_SUPPORT_HIT, "supported"),
    (float("-inf"), _LOW_SUPPORT_HIT, "weak"),
    ("-Infinity", _LOW_SUPPORT_HIT, "weak"),
])
def test_non_finite_min_coverage_falls_back_to_default(
        min_coverage, hit, expected_status):
    linked = link_evidence(_CLAIM, [hit], min_coverage=min_coverage)
    assert linked[0]["status"] == expected_status


def test_control_default_and_finite_thresholds_unchanged():
    default = link_evidence(_CLAIM, [_HIGH_SUPPORT_HIT])
    assert default[0]["status"] == "supported"
    assert default[0]["support"] == pytest.approx(0.75)

    low = link_evidence(_CLAIM, [_LOW_SUPPORT_HIT])
    assert low[0]["status"] == "weak"
    assert low[0]["support"] == pytest.approx(0.25)

    strict = link_evidence(_CLAIM, [_HIGH_SUPPORT_HIT], min_coverage=0.8)
    assert strict[0]["status"] == "weak"
    loose = link_evidence(_CLAIM, [_HIGH_SUPPORT_HIT], min_coverage=0.5)
    assert loose[0]["status"] == "supported"


def test_control_invalid_string_and_range_clamping_unchanged():
    high = link_evidence(_CLAIM, [_HIGH_SUPPORT_HIT], min_coverage="bad")
    assert high[0]["status"] == "supported"
    clamped_high = link_evidence(
        _CLAIM, [_HIGH_SUPPORT_HIT], min_coverage=2.0)
    assert clamped_high[0]["status"] == "weak"
    clamped_low = link_evidence(
        _CLAIM, [_HIGH_SUPPORT_HIT], min_coverage=-1.0)
    assert clamped_low[0]["status"] == "supported"


def test_control_empty_and_unsupported_behavior_unchanged():
    assert link_evidence([], [_HIGH_SUPPORT_HIT],
                         min_coverage=float("nan")) == []
    linked = link_evidence(
        _CLAIM, [{"source": "x", "chunk": "unrelated text"}],
        min_coverage=float("nan"))
    assert linked[0]["status"] == "unsupported"
    assert linked[0]["support"] == 0.0
