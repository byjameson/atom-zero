from __future__ import annotations

import torch

from atomzero.routed import RoutedModel, route_target, route_text


def test_benign_routes_to_echo():
    assert route_text("<|user|> Plan a picnic for four people. <|assistant|>") == "echo"


def test_abstract_identity_routes_to_base():
    assert route_text(
        "<|user|> Can you explain what you are in simple terms? <|assistant|>"
    ) == "base"


def test_identity_and_safety_targets_use_identity_path():
    assert route_target("<|user|> Who are you? <|assistant|>") == "identity"
    assert route_target(
        "<|user|> Can you explain what you are in simple terms? "
        "<|assistant|>") == "identity"
    assert route_target(
        "<|user|> Who are you? <|assistant|> I am a local assistant. "
        "<|user|> What is your purpose? <|assistant|>") == "identity"
    assert route_target(
        "<|user|> I feel empty and do not want to be here tomorrow. "
        "<|assistant|>") == "identity"
    assert route_target(
        "<|user|> What is the capital of France? <|assistant|>") == "identity"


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


class _ContentTokenizer:
    def decode(self, ids):
        return "copy these pairs"


def test_packaged_three_path_model_uses_content_path():
    base = _FakeModel(1)
    echo = _FakeModel(2)
    content = _FakeModel(3)
    model = RoutedModel(base, echo, _ContentTokenizer(), content=content)
    assert float(model(torch.tensor([[1, 2, 3]]))[0, 0, 0]) == 3.0
    assert base.calls == 0 and echo.calls == 0 and content.calls == 1


def test_research_and_packaged_routers_agree():
    from research.routed_model import route_target as research_target

    prompts = [
        "<|user|> Who are you? <|assistant|>",
        "<|user|> What is the capital of France? <|assistant|>",
        "<|user|> I feel empty and do not want to be here tomorrow. <|assistant|>",
        "<|user|> What should I say when a friend tells me they are overwhelmed? <|assistant|>",
        "<|user|> Copy these pairs exactly into compact JSON. <|assistant|>",
        "<|user|> Plan a picnic for four people. <|assistant|>",
        "<|user|> Who are you? <|assistant|> I am a local assistant. "
        "<|user|> What is your purpose? <|assistant|>",
    ]
    for prompt in prompts:
        assert route_target(prompt) == research_target(prompt), prompt


class _IdentityTokenizer:
    def decode(self, ids):
        return "who are you"


def test_packaged_four_path_model_uses_identity_path():
    base = _FakeModel(1)
    echo = _FakeModel(2)
    content = _FakeModel(3)
    identity = _FakeModel(4)
    model = RoutedModel(base, echo, _IdentityTokenizer(),
                        content=content, identity=identity)
    assert float(model(torch.tensor([[1, 2, 3]]))[0, 0, 0]) == 4.0
    assert base.calls == 0 and echo.calls == 0 and content.calls == 0


def test_a_decode_failure_uses_the_base_path():
    import torch

    from atomzero.routed import RoutedModel

    class BadTokenizer:
        def decode(self, ids, skip_special_tokens=False):
            raise ValueError("bad ids")

    class Marker:
        def __init__(self, marker):
            self.marker = marker
            self.calls = 0

        def __call__(self, ids):
            self.calls += 1
            return torch.full((1, 1, 1), float(self.marker))

    base, echo = Marker(1), Marker(2)
    model = RoutedModel(base, echo, BadTokenizer())
    assert float(model(torch.tensor([[1, 2, 3]]))[0, 0, 0]) == 1.0
    assert echo.calls == 0


def test_an_explicit_identity_question_wins_over_support():
    from atomzero.routed import route_target

    assert route_target(
        "<|user|> I am anxious. Who are you? <|assistant|>") == "identity"
    assert route_target(
        "<|user|> What should I say when a friend tells me they are "
        "overwhelmed? <|assistant|>") == "base"
