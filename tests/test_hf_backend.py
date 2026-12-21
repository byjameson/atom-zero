from atomzero.hf_backend import (ATOMZERO_SYSTEM, HFBackend,
                                  normalize_messages, resolve_device)


def test_atomzero_system_prompt_is_set():
    assert "Atom Zero" in ATOMZERO_SYSTEM
    assert HFBackend("unused").system == ATOMZERO_SYSTEM
    assert HFBackend("unused", system="custom").system == "custom"


def test_normalize_accepts_strings_dicts_and_pairs():
    out = normalize_messages([
        "hello",
        {"role": "assistant", "content": "hi"},
        ("user", "again"),
        {"role": "user", "content": "  "},
    ])
    assert out == [
        {"role": "user", "content": "hello"},
        {"role": "assistant", "content": "hi"},
        {"role": "user", "content": "again"},
    ]


def test_normalize_empty():
    assert normalize_messages(None) == []
    assert normalize_messages([]) == []


def test_resolve_device_explicit_wins():
    assert resolve_device("cpu") == "cpu"
    assert resolve_device("cuda:0") == "cuda:0"
    assert resolve_device(__import__("torch").device("cpu")) == "cpu"


def test_resolve_device_default_is_known():
    assert resolve_device() in {"cuda", "cpu"}


def test_normalize_messages_handles_none_and_content_parts():
    from atomzero.hf_backend import normalize_messages

    assert normalize_messages([
        {"role": "user", "content": "hi"},
        {"role": "assistant", "content": None}]) == [
        {"role": "user", "content": "hi"}]
    assert normalize_messages([
        {"role": "user",
         "content": [{"type": "text", "text": "hi"}]}]) == [
        {"role": "user", "content": "hi"}]


def test_the_requested_device_is_applied(monkeypatch):
    import sys
    import types

    import atomzero.hf_backend as hb

    class Tok:
        pad_token = None
        eos_token = "<eos>"
        eos_token_id = 2

    class Model:
        def __init__(self):
            self.moved = []

        def to(self, device):
            self.moved.append(str(device))
            return self

        def eval(self):
            return self

    model = Model()
    monkeypatch.setitem(sys.modules, "transformers", types.SimpleNamespace(
        AutoTokenizer=types.SimpleNamespace(
            from_pretrained=lambda *a, **k: Tok()),
        AutoModelForCausalLM=types.SimpleNamespace(
            from_pretrained=lambda *a, **k: model)))
    hb.HFBackend("stub", device="mps")._ensure_loaded()
    assert model.moved == ["mps"]


"""Hidden tests for hf_backend.normalize_messages top-level message inputs."""

import pytest

from atomzero.hf_backend import normalize_messages


@pytest.mark.parametrize(("value", "expected"), [
    ("hello", [{"role": "user", "content": "hello"}]),
    ({"role": "assistant", "content": "hi"},
     [{"role": "assistant", "content": "hi"}]),
    (("user", "again"), [{"role": "user", "content": "again"}]),
    ({"role": "user", "content": [{"text": "hi"}, {"text": "there"}]},
     [{"role": "user", "content": "hi there"}]),
])
def test_normalize_top_level_single_message(value, expected):
    assert normalize_messages(value) == expected


def test_control_none_and_empty_inputs_unchanged():
    assert normalize_messages(None) == []
    assert normalize_messages([]) == []
    assert normalize_messages("") == []


def test_control_list_of_mixed_messages_unchanged():
    out = normalize_messages([
        "hello",
        {"role": "assistant", "content": "hi"},
        ("user", "again"),
        {"role": "user", "content": "  "},
    ])
    assert out == [
        {"role": "user", "content": "hello"},
        {"role": "assistant", "content": "hi"},
        {"role": "user", "content": "again"},
    ]


def test_control_none_content_and_content_parts_in_list_unchanged():
    assert normalize_messages([
        {"role": "user", "content": "hi"},
        {"role": "assistant", "content": None},
    ]) == [{"role": "user", "content": "hi"}]
    assert normalize_messages([
        {"role": "user", "content": [{"type": "text", "text": "hi"}]},
    ]) == [{"role": "user", "content": "hi"}]
