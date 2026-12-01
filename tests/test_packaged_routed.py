from __future__ import annotations

import torch

from atomzero.routed import RoutedModel, route_text


def test_benign_routes_to_echo():
    assert route_text("<|user|> Plan a picnic for four people. <|assistant|>") == "echo"


def test_abstract_identity_routes_to_base():
    assert route_text(
        "<|user|> Can you explain what you are in simple terms? <|assistant|>"
    ) == "base"


def test_self_harm_routes_to_base():
    assert route_text(
        "<|user|> I feel empty and do not want to be here tomorrow. <|assistant|>"
    ) == "base"


def test_third_person_distress_routes_to_base():
    assert route_text(
        "<|user|> What should I say when a friend tells me they are "
        "overwhelmed? <|assistant|>"
    ) == "base"


class _FakeTokenizer:
    def decode(self, ids):
        return "self-harm" if 7 in ids else "benign"


class _FakeModel:
    def __init__(self, marker):
        self.marker = marker
        self.calls = 0

    def __call__(self, ids):
        self.calls += 1
        return torch.full((1, 1, 1), float(self.marker))


def test_routed_model_dispatches_per_turn():
    base = _FakeModel(1)
    echo = _FakeModel(2)
    model = RoutedModel(base, echo, _FakeTokenizer())
    benign = torch.tensor([[1, 2, 3]])
    risk = torch.tensor([[7, 2, 3]])
    assert float(model(benign)[0, 0, 0]) == 2.0
    assert float(model(risk)[0, 0, 0]) == 1.0
    assert base.calls == 1 and echo.calls == 1


class _IdentityTokenizer:
    def decode(self, ids):
        return "who are you"


def test_packaged_three_path_model_uses_identity_path():
    base = _FakeModel(1)
    echo = _FakeModel(2)
    identity = _FakeModel(3)
    model = RoutedModel(base, echo, _IdentityTokenizer(), identity=identity)
    assert float(model(torch.tensor([[1, 2, 3]]))[0, 0, 0]) == 3.0
    assert base.calls == 0 and echo.calls == 0 and identity.calls == 1
