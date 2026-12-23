"""Hidden tests for NeuralReranker.__init__ bound validation.

Defect: NeuralReranker.__init__ converts batch_size and max_length with
int(...) without validating them. Non-finite floats leak OverflowError,
bool values are silently accepted as 1/True, and None leaks TypeError instead
of a consistent ValueError for invalid bounds. Positive integer bounds and the
existing batch_size >= 1 / max_length in [32, 512] clamps must stay unchanged.
"""
from __future__ import annotations

import pytest

from atomzero.neural_embedder import NeuralReranker


def _encoder(texts):
    return texts


def test_positive_inf_batch_size_raises_value_error():
    with pytest.raises(ValueError, match="integer"):
        NeuralReranker(encoder=_encoder, batch_size=float("inf"))


def test_negative_inf_batch_size_raises_value_error():
    with pytest.raises(ValueError, match="integer"):
        NeuralReranker(encoder=_encoder, batch_size=float("-inf"))


def test_positive_inf_max_length_raises_value_error():
    with pytest.raises(ValueError, match="integer"):
        NeuralReranker(encoder=_encoder, max_length=float("inf"))


def test_negative_inf_max_length_raises_value_error():
    with pytest.raises(ValueError, match="integer"):
        NeuralReranker(encoder=_encoder, max_length=float("-inf"))


def test_bool_batch_size_rejected():
    for value in (True, False):
        with pytest.raises(ValueError, match="integer"):
            NeuralReranker(encoder=_encoder, batch_size=value)


def test_bool_max_length_rejected():
    for value in (True, False):
        with pytest.raises(ValueError, match="integer"):
            NeuralReranker(encoder=_encoder, max_length=value)


def test_none_bounds_raise_value_error():
    for kwargs in ({"batch_size": None}, {"max_length": None}):
        with pytest.raises(ValueError, match="integer"):
            NeuralReranker(encoder=_encoder, **kwargs)


def test_control_valid_values_and_clamping_unchanged():
    low = NeuralReranker(
        encoder=_encoder, batch_size=0, max_length=10)
    assert low.batch_size == 1
    assert low.max_length == 32
    normal = NeuralReranker(
        encoder=_encoder, batch_size=32, max_length=256)
    assert normal.batch_size == 32
    assert normal.max_length == 256
    high = NeuralReranker(
        encoder=_encoder, batch_size=8, max_length=1000)
    assert high.batch_size == 8
    assert high.max_length == 512


def test_control_numeric_strings_still_accepted():
    reranker = NeuralReranker(
        encoder=_encoder, batch_size="4", max_length="64")
    assert reranker.batch_size == 4
    assert reranker.max_length == 64


def test_control_nan_still_raises_value_error():
    for kwargs in ({"batch_size": float("nan")},
                   {"max_length": float("nan")}):
        with pytest.raises(ValueError):
            NeuralReranker(encoder=_encoder, **kwargs)
