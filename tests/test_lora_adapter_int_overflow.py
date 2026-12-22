"""Self-contained hidden tests for lora._adapter_int non-finite handling."""
from __future__ import annotations

import pytest

from atomzero import lora
from atomzero.lora import AdapterMergeError


def test_adapter_int_rejects_positive_infinity():
    with pytest.raises(AdapterMergeError, match="must be an integer"):
        lora._adapter_int(float("inf"), "r_attn")


def test_adapter_int_rejects_negative_infinity():
    with pytest.raises(AdapterMergeError, match="must be an integer"):
        lora._adapter_int(float("-inf"), "r_mlp")


def test_normalize_geometry_rejects_infinite_rank():
    with pytest.raises(AdapterMergeError):
        lora._normalize_geometry(
            {"r_attn": float("inf"), "r_mlp": 0}, "adapter")


def test_normalize_geometry_rejects_infinite_alpha():
    with pytest.raises(AdapterMergeError):
        lora._normalize_geometry(
            {"r_attn": 4, "r_mlp": 0, "alpha_attn": float("inf")},
            "adapter")


def test_load_adapter_rejects_infinite_config_json(monkeypatch, tmp_path):
    (tmp_path / "adapter.pt").write_bytes(b"placeholder")
    (tmp_path / "config.json").write_text(
        '{"r_attn": Infinity, "r_mlp": 0}', encoding="utf-8")
    monkeypatch.setattr(
        lora.torch, "load",
        lambda *args, **kwargs: {"lora": {}, "config": {}})
    with pytest.raises(AdapterMergeError):
        lora.load_adapter(tmp_path)


def test_control_integral_values_are_accepted():
    assert lora._adapter_int(8, "r_attn") == 8
    assert lora._adapter_int(8.0, "r_attn") == 8


def test_control_valid_geometry_is_canonicalized():
    assert lora._normalize_geometry(
        {"r_attn": 4, "r_mlp": 2, "alpha_attn": 8, "alpha_mlp": 4},
        "adapter") == {
        "r_attn": 4, "alpha_attn": 8, "r_mlp": 2, "alpha_mlp": 4,
    }
    assert lora._normalize_geometry(
        {"r_attn": 0, "r_mlp": 0, "alpha_attn": 9, "alpha_mlp": 9},
        "adapter") == {
        "r_attn": 0, "alpha_attn": 0, "r_mlp": 0, "alpha_mlp": 0,
    }


@pytest.mark.parametrize("bad", [True, False, 1.5, float("nan"), "2", None])
def test_control_bool_fraction_nan_string_and_none_still_rejected(bad):
    with pytest.raises(AdapterMergeError):
        lora._adapter_int(bad, "r_attn")


def test_control_negative_geometry_still_rejected():
    with pytest.raises(AdapterMergeError):
        lora._normalize_geometry({"r_attn": -1, "r_mlp": 0}, "adapter")
    with pytest.raises(AdapterMergeError):
        lora._normalize_geometry(
            {"r_attn": 4, "r_mlp": 0, "alpha_attn": 0}, "adapter")
