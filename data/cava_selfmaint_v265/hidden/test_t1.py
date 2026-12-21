"""Hidden tests for teacher_verification._validated_result status/count checks."""
from __future__ import annotations

import pytest

from atomzero.teacher_verification import verification_event, verify_answer

SUPPORTED_ANSWER = "The Skyline battery lasts 8 hours."
HITS = [{
    "source": "battery.md",
    "chunk": "The Skyline battery lasts 8 hours.",
}]


def _valid_result() -> dict:
    return dict(verify_answer(SUPPORTED_ANSWER, HITS))


def test_empty_status_rejects_claims_and_sources():
    result = _valid_result()
    result.update({
        "status": "empty",
        "reason_code": "no_claims",
        "verified": False,
        "claim_count": 1,
        "supported_count": 1,
        "weak_count": 0,
        "unsupported_count": 0,
        "conflict_count": 0,
        "source_count": 1,
    })
    with pytest.raises(ValueError):
        verification_event(result)


def test_empty_status_rejects_conflict_only():
    result = _valid_result()
    result.update({
        "status": "empty",
        "reason_code": "no_claims",
        "verified": False,
        "claim_count": 0,
        "supported_count": 0,
        "weak_count": 0,
        "unsupported_count": 0,
        "conflict_count": 1,
        "source_count": 0,
    })
    with pytest.raises(ValueError):
        verification_event(result)


def test_conflicted_status_requires_conflict():
    result = _valid_result()
    result.update({
        "status": "conflicted",
        "reason_code": "contradiction",
        "verified": False,
        "claim_count": 2,
        "supported_count": 2,
        "weak_count": 0,
        "unsupported_count": 0,
        "conflict_count": 0,
        "source_count": 1,
    })
    with pytest.raises(ValueError):
        verification_event(result)


def test_conflicted_status_requires_claims():
    result = _valid_result()
    result.update({
        "status": "conflicted",
        "reason_code": "contradiction",
        "verified": False,
        "claim_count": 0,
        "supported_count": 0,
        "weak_count": 0,
        "unsupported_count": 0,
        "conflict_count": 1,
        "source_count": 0,
    })
    with pytest.raises(ValueError):
        verification_event(result)


def test_insufficient_support_requires_weak_or_unsupported():
    result = _valid_result()
    result.update({
        "status": "unverified",
        "reason_code": "insufficient_support",
        "verified": False,
        "claim_count": 1,
        "supported_count": 1,
        "weak_count": 0,
        "unsupported_count": 0,
        "conflict_count": 0,
        "source_count": 1,
    })
    with pytest.raises(ValueError):
        verification_event(result)


def test_no_sources_requires_zero_sources():
    result = _valid_result()
    result.update({
        "status": "unverified",
        "reason_code": "no_sources",
        "verified": False,
        "claim_count": 1,
        "supported_count": 1,
        "weak_count": 0,
        "unsupported_count": 0,
        "conflict_count": 0,
        "source_count": 1,
    })
    with pytest.raises(ValueError):
        verification_event(result)


def test_no_sources_rejects_weak_claim():
    result = _valid_result()
    result.update({
        "status": "unverified",
        "reason_code": "no_sources",
        "verified": False,
        "claim_count": 1,
        "supported_count": 0,
        "weak_count": 1,
        "unsupported_count": 0,
        "conflict_count": 0,
        "source_count": 0,
    })
    with pytest.raises(ValueError):
        verification_event(result)


def test_verified_status_rejects_zero_claims():
    result = _valid_result()
    result.update({
        "status": "verified",
        "reason_code": "all_claims_supported",
        "verified": True,
        "claim_count": 0,
        "supported_count": 0,
        "weak_count": 0,
        "unsupported_count": 0,
        "conflict_count": 0,
        "source_count": 0,
    })
    with pytest.raises(ValueError):
        verification_event(result)


def test_control_valid_verified_result_still_builds_event():
    event = verification_event(_valid_result())
    assert event["status"] == "verified"
    assert event["verified"] is True
    assert event["promotable"] is True
    assert event["growth_event"] == "verified_teacher"
    assert event["requires_human"] is True


def test_control_empty_result_is_valid_event():
    result = dict(verify_answer("Hi.", HITS))
    event = verification_event(result)
    assert event["status"] == "empty"
    assert event["reason_code"] == "no_claims"
    assert event["promotable"] is False


def test_control_conflicted_result_is_valid_event():
    answer = (
        "The Skyline battery lasts 8 hours. "
        "The Skyline battery lasts 10 hours.")
    result = dict(verify_answer(answer, HITS))
    assert result["status"] == "conflicted"
    assert result["conflict_count"] >= 1
    event = verification_event(result)
    assert event["status"] == "conflicted"
    assert event["reason_code"] == "contradiction"
    assert event["promotable"] is False


def test_control_no_sources_result_is_valid_event():
    result = dict(verify_answer(
        SUPPORTED_ANSWER,
        [{"chunk": "The Skyline battery lasts 8 hours."}]))
    assert result["reason_code"] == "no_sources"
    event = verification_event(result)
    assert event["status"] == "unverified"
    assert event["reason_code"] == "no_sources"
    assert event["source_count"] == 0
    assert event["promotable"] is False


def test_control_weak_result_is_valid_event():
    answer = "The Skyline battery warranty covers five years."
    result = dict(verify_answer(answer, HITS))
    assert result["reason_code"] == "insufficient_support"
    assert result["weak_count"] + result["unsupported_count"] >= 1
    event = verification_event(result)
    assert event["status"] == "unverified"
    assert event["promotable"] is False


def test_control_verified_result_still_rejects_conflicts():
    result = _valid_result()
    result["conflict_count"] = 1
    with pytest.raises(ValueError):
        verification_event(result)
