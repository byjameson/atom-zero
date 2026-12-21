"""Hidden tests for lora.merge_adapter_state_dicts rank validation."""
from __future__ import annotations

import pytest

from atomzero.lora import AdapterMergeError, merge_adapter_state_dicts


def _adapters(tmp_path) -> list[str]:
    return [str(tmp_path / "missing-adapter")]


def test_fractional_float_rank_is_rejected(tmp_path):
    with pytest.raises(AdapterMergeError, match="rank must be an integer"):
        merge_adapter_state_dicts(
            _adapters(tmp_path), mode="ab", rank=2.5)


def test_non_integral_float_rank_is_rejected(tmp_path):
    with pytest.raises(AdapterMergeError, match="rank must be an integer"):
        merge_adapter_state_dicts(
            _adapters(tmp_path), mode="ab", rank=1.0000001)


def test_numeric_string_rank_is_rejected(tmp_path):
    with pytest.raises(AdapterMergeError, match="rank must be an integer"):
        merge_adapter_state_dicts(
            _adapters(tmp_path), mode="ab", rank="2")


def test_positive_infinity_rank_raises_merge_error(tmp_path):
    with pytest.raises(AdapterMergeError, match="rank must be an integer"):
        merge_adapter_state_dicts(
            _adapters(tmp_path), mode="ab", rank=float("inf"))


def test_negative_infinity_rank_raises_merge_error(tmp_path):
    with pytest.raises(AdapterMergeError, match="rank must be an integer"):
        merge_adapter_state_dicts(
            _adapters(tmp_path), mode="ab", rank=float("-inf"))


def test_control_integer_rank_still_reaches_adapter_loading(tmp_path):
    with pytest.raises(AdapterMergeError, match="adapter.pt missing"):
        merge_adapter_state_dicts(
            _adapters(tmp_path), mode="ab", rank=2)


def test_control_integral_float_rank_still_reaches_adapter_loading(tmp_path):
    with pytest.raises(AdapterMergeError, match="adapter.pt missing"):
        merge_adapter_state_dicts(
            _adapters(tmp_path), mode="ab", rank=2.0)


def test_control_zero_rank_is_rejected_as_below_one(tmp_path):
    with pytest.raises(AdapterMergeError, match=">= 1"):
        merge_adapter_state_dicts(
            _adapters(tmp_path), mode="ab", rank=0)


def test_control_negative_integer_rank_is_below_one(tmp_path):
    with pytest.raises(AdapterMergeError, match=">= 1"):
        merge_adapter_state_dicts(
            _adapters(tmp_path), mode="ab", rank=-2)


def test_control_bool_rank_is_rejected(tmp_path):
    with pytest.raises(AdapterMergeError, match="rank must be an integer"):
        merge_adapter_state_dicts(
            _adapters(tmp_path), mode="ab", rank=True)


def test_control_nan_rank_is_rejected(tmp_path):
    with pytest.raises(AdapterMergeError, match="rank must be an integer"):
        merge_adapter_state_dicts(
            _adapters(tmp_path), mode="ab", rank=float("nan"))


def test_control_none_rank_still_reaches_adapter_loading(tmp_path):
    with pytest.raises(AdapterMergeError, match="adapter.pt missing"):
        merge_adapter_state_dicts(
            _adapters(tmp_path), mode="ab", rank=None)


def test_control_unknown_mode_is_rejected_before_rank(tmp_path):
    with pytest.raises(AdapterMergeError, match="unknown merge mode"):
        merge_adapter_state_dicts(
            _adapters(tmp_path), mode="bogus", rank=2.5)


def test_control_empty_adapters_is_rejected_before_rank(tmp_path):
    with pytest.raises(AdapterMergeError, match="at least one adapter"):
        merge_adapter_state_dicts([], mode="ab", rank=2.5)
