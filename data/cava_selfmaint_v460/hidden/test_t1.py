"""Hidden audit75 tests: teacher_verification._payload non-string keys.

Target: atomzero/teacher_verification.py::_payload(). Unknown-key reporting
does `sorted(set(data) - INPUT_KEYS)` and `", ".join(unknown)`, which raises
TypeError for non-string keys instead of the documented ValueError('answer
input has unknown key(s): ...'). Non-string unknown keys must raise the
documented ValueError with stringified keys; valid payloads, missing keys,
non-mapping inputs and plain string unknown-key errors stay unchanged.
CPU-only deterministic.
"""
from __future__ import annotations

import pytest

from atomzero.teacher_verification import _payload


# ---------------------------------------------------------------- defects

def test_defect_single_int_unknown_key_raises_value_error():
    with pytest.raises(ValueError, match="unknown key"):
        _payload({"answer": "x", "hits": [], 1: "y"})


def test_defect_mixed_int_and_string_unknown_keys_raise_value_error():
    with pytest.raises(ValueError, match="unknown key") as excinfo:
        _payload({"answer": "x", "hits": [], 1: "a", "bad": "b"})
    message = str(excinfo.value)
    assert "1" in message and "bad" in message


def test_defect_none_and_float_keys_raise_value_error():
    with pytest.raises(ValueError, match="unknown key"):
        _payload({"answer": "x", "hits": [], None: 1})
    with pytest.raises(ValueError, match="unknown key"):
        _payload({"answer": "x", "hits": [], 1.5: "x"})


def test_defect_bool_and_tuple_keys_raise_value_error():
    with pytest.raises(ValueError, match="unknown key"):
        _payload({"answer": "x", "hits": [], True: "x"})
    with pytest.raises(ValueError, match="unknown key"):
        _payload({"answer": "x", "hits": [], (1, 2): "x"})


def test_defect_non_string_unknown_key_never_leaks_type_error():
    for key in (1, None, 1.5, True, (1, 2)):
        try:
            _payload({"answer": "x", "hits": [], key: "v"})
        except ValueError:
            pass
        except TypeError:
            pytest.fail(f"TypeError leaked for key {key!r}")
        else:
            pytest.fail(f"expected ValueError for key {key!r}")


# ---------------------------------------------------------------- controls

def test_control_valid_payload_unchanged():
    answer, hits = _payload({"answer": "ok", "hits": [{"chunk": "c"}]})
    assert answer == "ok"
    assert hits == [{"chunk": "c"}]


def test_control_string_unknown_key_message_unchanged():
    with pytest.raises(ValueError) as excinfo:
        _payload({"answer": "x", "hits": [], "bad": 1})
    assert str(excinfo.value) == "answer input has unknown key(s): bad"


def test_control_missing_required_keys_unchanged():
    with pytest.raises(ValueError, match="answer is required"):
        _payload({"hits": []})
    with pytest.raises(ValueError, match="hits are required"):
        _payload({"answer": "x"})


def test_control_non_mapping_inputs_unchanged():
    for bad in ([], "x", None, 3):
        with pytest.raises(ValueError, match="must be a JSON object"):
            _payload(bad)


def test_control_known_keys_only_in_any_order_unchanged():
    answer, hits = _payload({"hits": [1, 2], "answer": 42})
    assert answer == 42
    assert hits == [1, 2]
