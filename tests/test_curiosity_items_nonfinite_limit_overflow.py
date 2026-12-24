"""Hidden audit77 tests: curiosity_items non-finite/invalid limit contract.

Target: atomzero/curiosity.py::curiosity_items(). `int(limit)` is unguarded, so
inf/-inf raise OverflowError, nan raises plain ValueError and bad types raise
TypeError, escaping instead of the module's documented CuriosityError contract
(sibling propose_from_gaps catches all three and raises CuriosityError).
Invalid/non-finite limit must raise CuriosityError (never OverflowError/plain
ValueError/TypeError); valid int/integral float/numeric string, zero/negative
limits, filtering and queue=None behavior stay unchanged. CPU-only.
"""
from __future__ import annotations

import pytest

from atomzero.curiosity import CuriosityError, curiosity_items


class _Queue:
    def __init__(self, items):
        self.items = [dict(item) for item in items]

    def list(self):
        return [dict(item) for item in self.items]


def _queue():
    return _Queue([
        {"id": "r1", "kind": "curiosity"},
        {"id": "r2", "kind": "search"},
        {"id": "r3", "kind": "curiosity"},
        {"id": "r4", "kind": "curiosity"},
        {"id": "r5", "kind": "curiosity"},
    ])


# ---------------------------------------------------------------- defects

def test_defect_limit_positive_inf_raises_curiosity_error():
    with pytest.raises(CuriosityError):
        curiosity_items(_queue(), limit=float("inf"))


def test_defect_limit_negative_inf_raises_curiosity_error():
    with pytest.raises(CuriosityError):
        curiosity_items(_queue(), limit=float("-inf"))


def test_defect_limit_nan_raises_curiosity_error():
    with pytest.raises(CuriosityError):
        curiosity_items(_queue(), limit=float("nan"))


def test_defect_bad_types_and_strings_raise_curiosity_error():
    for bad in ("bad", None, object(), []):
        with pytest.raises(CuriosityError):
            curiosity_items(_queue(), limit=bad)


def test_defect_invalid_limit_never_leaks_overflow_or_type_error():
    queue = _queue()
    for bad in (float("inf"), float("-inf"), float("nan"), "bad", None):
        try:
            curiosity_items(queue, limit=bad)
        except CuriosityError:
            pass
        except (OverflowError, TypeError):
            pytest.fail(f"non-CuriosityError leaked for limit={bad!r}")
        except ValueError as exc:
            if type(exc) is not CuriosityError:
                pytest.fail(f"plain ValueError leaked for limit={bad!r}")
        else:
            pytest.fail(f"expected CuriosityError for limit={bad!r}")


# ---------------------------------------------------------------- controls

def test_control_valid_integer_limits_unchanged():
    queue = _queue()
    assert [item["id"] for item in curiosity_items(queue, limit=1)] == ["r1"]
    assert [item["id"] for item in curiosity_items(queue, limit=2)] == [
        "r1", "r3"]
    assert [item["id"] for item in curiosity_items(queue, limit=10)] == [
        "r1", "r3", "r4", "r5"]
    assert curiosity_items(queue, limit=0) == []
    assert curiosity_items(queue, limit=-5) == []


def test_control_integral_float_and_numeric_string_limits():
    queue = _queue()
    assert [item["id"] for item in curiosity_items(queue, limit=2.0)] == [
        "r1", "r3"]
    assert [item["id"] for item in curiosity_items(queue, limit="2")] == [
        "r1", "r3"]


def test_control_queue_none_returns_empty_even_nonfinite():
    assert curiosity_items(None, limit=float("inf")) == []
    assert curiosity_items(None, limit=float("nan")) == []
    assert curiosity_items(None, limit="bad") == []


def test_control_filters_non_curiosity_items():
    queue = _Queue([
        {"id": "s1", "kind": "search"},
        {"id": "c1", "kind": "curiosity"},
        {"id": "s2", "kind": "search"},
        {"id": "c2", "kind": "curiosity"},
    ])
    assert [item["id"] for item in curiosity_items(queue)] == ["c1", "c2"]
    assert [item["id"] for item in curiosity_items(queue, limit=1)] == ["c1"]


def test_control_empty_queue_and_default_limit():
    assert curiosity_items(_Queue([])) == []
    queue = _queue()
    assert len(curiosity_items(queue)) == 4
    assert len(curiosity_items(queue, limit=3)) == 3
