"""Self-contained hidden tests for lora.normalize_adapter_weights count."""
from __future__ import annotations

import pytest

from atomzero.lora import AdapterMergeError, normalize_adapter_weights


def test_bool_true_count_is_rejected():
    with pytest.raises(AdapterMergeError):
        normalize_adapter_weights(None, True)


def test_fractional_float_count_is_rejected():
    with pytest.raises(AdapterMergeError):
        normalize_adapter_weights(None, 1.5)


def test_numeric_string_count_is_rejected():
    with pytest.raises(AdapterMergeError):
        normalize_adapter_weights(None, "2")


def test_none_count_is_rejected():
    with pytest.raises(AdapterMergeError):
        normalize_adapter_weights(None, None)


def test_nan_count_is_rejected():
    with pytest.raises(AdapterMergeError):
        normalize_adapter_weights(None, float("nan"))


def test_control_equal_weights_are_returned():
    assert normalize_adapter_weights(None, 3) == pytest.approx(
        [1 / 3, 1 / 3, 1 / 3])


def test_control_explicit_weights_are_normalized():
    assert normalize_adapter_weights([1, 3], 2) == [0.25, 0.75]


def test_control_zero_weight_is_preserved():
    assert normalize_adapter_weights([0, 2], 2) == [0.0, 1.0]


def test_control_zero_and_negative_counts_still_raise_merge_error():
    with pytest.raises(AdapterMergeError):
        normalize_adapter_weights(None, 0)
    with pytest.raises(AdapterMergeError):
        normalize_adapter_weights(None, -1)


def test_control_length_mismatch_still_raises_merge_error():
    with pytest.raises(AdapterMergeError, match="one value per adapter"):
        normalize_adapter_weights([1], 2)


def test_control_bad_weight_values_still_raise_merge_error():
    with pytest.raises(AdapterMergeError):
        normalize_adapter_weights([True, 1], 2)
    with pytest.raises(AdapterMergeError):
        normalize_adapter_weights([1, float("nan")], 2)
    with pytest.raises(AdapterMergeError):
        normalize_adapter_weights([0, 0], 2)
