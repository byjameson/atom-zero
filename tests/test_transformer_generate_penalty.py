"""Hidden tests for transformer.generate repetition_penalty validation."""
from __future__ import annotations

import pytest
import torch

from atomzero.transformer import generate


class FakeModel:
    max_seq = 8

    def __init__(self, winner=1):
        self.winner = winner

    def eval(self):
        return self

    def __call__(self, x):
        logits = torch.full((x.shape[0], x.shape[1], 8), -10.0)
        logits[..., self.winner] = 10.0
        return logits


class FakeTokenizer:
    def token_to_id(self, name):
        return {"<|end|>": 2, "<|user|>": 3, "<|assistant|>": 4}.get(name, 0)

    def encode(self, prompt):
        return type("Encoded", (), {"ids": [1] if prompt else []})()

    def decode(self, ids, skip_special_tokens=False):
        return "|".join(str(value) for value in ids)


@pytest.mark.parametrize("penalty", [
    0,
    -1.0,
    float("nan"),
    float("inf"),
    True,
    False,
    "1.1",
])
def test_generate_rejects_invalid_repetition_penalty(penalty):
    with pytest.raises(ValueError):
        generate(
            FakeModel(), FakeTokenizer(), "hello", max_new=2,
            temperature=0.8, top_k=5, repetition_penalty=penalty,
            device="cpu")


def test_control_valid_float_and_int_penalties_generate():
    for penalty in (1, 1.0, 1.1):
        text, stop = generate(
            FakeModel(), FakeTokenizer(), "hello", max_new=2,
            temperature=0.8, top_k=5, repetition_penalty=penalty,
            device="cpu")
        assert text == "1|1"
        assert stop == "max"


def test_control_sampling_controls_and_banned_ids_unchanged():
    text, stop = generate(
        FakeModel(), FakeTokenizer(), "hello", max_new=2,
        temperature=0.5, top_k=3, repetition_penalty=1.0,
        banned_ids=(7,), device="cpu")
    assert text == "1|1"
    assert stop == "max"


def test_control_end_token_stops_generation():
    text, stop = generate(
        FakeModel(winner=2), FakeTokenizer(), "hello", max_new=2,
        temperature=0.8, top_k=5, repetition_penalty=1.0,
        device="cpu")
    assert text == ""
    assert stop == "end"
