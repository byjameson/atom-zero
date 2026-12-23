"""Hidden audit68 tests: MemoryExtractor max_items validation.

Target: atomzero/memory_extractor.py::MemoryExtractor.__init__(). It blindly
does int(max_items), so bool values are accepted, fractional/negative/zero
limits silently truncate or disable extraction, non-numeric strings are
accepted, and inf raises OverflowError rather than ValueError. max_items must
be a positive non-bool integer; valid limits, prompt formatting and proposal
parsing stay unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import pytest

from atomzero.memory_extractor import MemoryExtractor, parse_proposals


# ---------------------------------------------------------------- defects

def test_defect_bool_true_rejected():
    with pytest.raises(ValueError):
        MemoryExtractor(max_items=True)


def test_defect_bool_false_rejected():
    with pytest.raises(ValueError):
        MemoryExtractor(max_items=False)


def test_defect_zero_rejected():
    with pytest.raises(ValueError):
        MemoryExtractor(max_items=0)


def test_defect_negative_rejected():
    with pytest.raises(ValueError):
        MemoryExtractor(max_items=-1)


def test_defect_fractional_float_rejected():
    with pytest.raises(ValueError):
        MemoryExtractor(max_items=2.5)


def test_defect_integral_float_rejected():
    with pytest.raises(ValueError):
        MemoryExtractor(max_items=2.0)


@pytest.mark.parametrize("value", [float("inf"), float("-inf"), float("nan")])
def test_defect_non_finite_rejected_with_value_error(value):
    with pytest.raises(ValueError):
        MemoryExtractor(max_items=value)


def test_defect_numeric_string_rejected():
    with pytest.raises(ValueError):
        MemoryExtractor(max_items="3")


def test_defect_none_rejected():
    with pytest.raises(ValueError):
        MemoryExtractor(max_items=None)


# ---------------------------------------------------------------- controls

def test_control_default_and_positive_limits_unchanged():
    default = MemoryExtractor()
    assert default.max_items == 8
    assert "at most 8" in default.prompt("remember this")
    custom = MemoryExtractor(max_items=3)
    assert custom.max_items == 3
    assert "at most 3" in custom.prompt("remember this")


def test_control_propose_respects_valid_limit():
    raw = (
        '[{"type":"task","value":"one","confidence":0.9},'
        '{"type":"task","value":"two","confidence":0.9},'
        '{"type":"task","value":"three","confidence":0.9}]'
    )
    extractor = MemoryExtractor(generator=lambda prompt: raw, max_items=2)
    proposals = extractor.propose("one two three")
    assert [item["value"] for item in proposals] == ["one", "two"]


def test_control_parse_proposals_direct_limit_unchanged():
    raw = '[{"type":"fact","value":"a"},{"type":"fact","value":"b"}]'
    assert len(parse_proposals(raw, max_items=1)) == 1
    assert len(parse_proposals(raw, max_items=5)) == 2
