"""Hidden tests for teacher_verification reason_code validation.

Defect: ``_validated_result`` checks ``reason not in allowed`` where ``allowed``
is a set.  An unhashable malformed ``reason_code`` (list/dict/set) raises
``TypeError: unhashable type`` instead of the documented ``ValueError`` from
``verification_event``.
"""
from __future__ import annotations

import pytest

from atomzero.teacher_verification import verification_event


EMPTY = {
    "status": "empty",
    "reason_code": "no_claims",
    "verified": False,
    "claim_count": 0,
    "supported_count": 0,
    "weak_count": 0,
    "unsupported_count": 0,
    "conflict_count": 0,
    "source_count": 0,
}

VERIFIED = {
    "status": "verified",
    "reason_code": "all_claims_supported",
    "verified": True,
    "claim_count": 1,
    "supported_count": 1,
    "weak_count": 0,
    "unsupported_count": 0,
    "conflict_count": 0,
    "source_count": 1,
}


def test_unhashable_reason_code_list_raises_value_error():
    result = dict(EMPTY, reason_code=["no_claims"])
    with pytest.raises(ValueError, match="reason_code is not valid"):
        verification_event(result)


def test_unhashable_reason_code_dict_raises_value_error():
    result = dict(EMPTY, reason_code={"code": "no_claims"})
    with pytest.raises(ValueError, match="reason_code is not valid"):
        verification_event(result)


def test_unhashable_reason_code_tuple_raises_value_error():
    result = dict(EMPTY, reason_code=(["no_claims"],))
    with pytest.raises(ValueError, match="reason_code is not valid"):
        verification_event(result)


@pytest.mark.parametrize("value", [None, 5, True])
def test_control_non_string_hashable_reason_codes_still_value_error(value):
    result = dict(EMPTY, reason_code=value)
    with pytest.raises(ValueError, match="reason_code is not valid"):
        verification_event(result)


def test_control_invalid_string_reason_code_still_value_error():
    result = dict(VERIFIED, reason_code="no_claims")
    with pytest.raises(ValueError, match="reason_code is not valid"):
        verification_event(result)


def test_control_valid_results_events_unchanged():
    empty = verification_event(dict(EMPTY))
    assert empty["status"] == "empty"
    assert empty["reason_code"] == "no_claims"
    assert empty["verified"] is False
    assert empty["promotable"] is False
    verified = verification_event(dict(VERIFIED))
    assert verified["status"] == "verified"
    assert verified["verified"] is True
    assert verified["promotable"] is True
    assert verified["growth_event"] == "verified_teacher"
    failed = verification_event(dict(VERIFIED), outcome="failure")
    assert failed["verified"] is True
    assert failed["promotable"] is False


def test_control_malformed_result_shapes_still_value_error():
    with pytest.raises(ValueError, match="result.status must be one of"):
        verification_event(dict(VERIFIED, status="unknown"))
    with pytest.raises(ValueError, match="result.verified must be a boolean"):
        verification_event(dict(VERIFIED, verified=1))
    with pytest.raises(ValueError, match="result.verified does not match"):
        verification_event(dict(VERIFIED, verified=False))
    with pytest.raises(ValueError, match="claim_count must be a non-negative"):
        verification_event(dict(VERIFIED, claim_count=-1))
    with pytest.raises(ValueError, match="counts do not add up"):
        verification_event(dict(VERIFIED, claim_count=2))
