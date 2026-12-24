"""Hidden audit84 tests: chat_human._normalize_tags malformed containers.

Target: atomzero/chat_human.py::_normalize_tags. The helper assumes every
non-None/non-string value is an iterable of tag strings: ints/bools/objects
leak TypeError, dicts leak keys as tags, and bytes/bytearray leak integer byte
codes as tags. Malformed non-list containers must raise ValueError; valid
None, comma strings, lists/tuples/sets/generators and tag rules stay unchanged.
"""
from __future__ import annotations

import pytest

from atomzero.chat_human import _normalize_tags


def _err():
    return "tags must use letters, numbers, - or _"


# ---------------------------------------------------------------- defects

def test_defect_non_iterable_values_raise_value_error():
    for value in (123, 1.5, True, object()):
        with pytest.raises(ValueError) as excinfo:
            _normalize_tags(value)
        assert _err() in str(excinfo.value)


def test_defect_dict_container_raises_not_keys():
    with pytest.raises(ValueError):
        _normalize_tags({"work": 1, "home": 2})


def test_defect_bytes_container_raises_not_byte_codes():
    with pytest.raises(ValueError):
        _normalize_tags(b"work")


def test_defect_bytearray_container_raises():
    with pytest.raises(ValueError):
        _normalize_tags(bytearray(b"work"))


# ---------------------------------------------------------------- controls

def test_none_and_empty_string_controls():
    assert _normalize_tags(None) == []
    assert _normalize_tags("") == []
    assert _normalize_tags("   ") == []


def test_comma_string_splits_and_normalizes():
    assert _normalize_tags("Work, HOME , #urgent") == [
        "work", "home", "urgent"]


def test_list_normalizes_lowercase_hash_and_dedupes():
    assert _normalize_tags(["#Work", "HOME", "work"]) == ["work", "home"]


def test_tuple_and_set_containers_supported():
    assert _normalize_tags((" alpha ", "beta")) == ["alpha", "beta"]
    assert set(_normalize_tags({"work", "home"})) == {"work", "home"}


def test_generator_container_supported():
    gen = (tag for tag in ["phase-1", "phase_2"])
    assert _normalize_tags(gen) == ["phase-1", "phase_2"]


def test_invalid_tag_text_and_length_validation_unchanged():
    with pytest.raises(ValueError) as excinfo:
        _normalize_tags(["bad tag!"])
    assert _err() in str(excinfo.value)
    with pytest.raises(ValueError):
        _normalize_tags(["a" * 25])


def test_tag_limit_validation_unchanged():
    tags = [f"tag{i}" for i in range(6)]
    with pytest.raises(ValueError) as excinfo:
        _normalize_tags(tags)
    assert "at most" in str(excinfo.value)
