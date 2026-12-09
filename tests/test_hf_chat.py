"""Tests for the identity-only HF chat CLI without loading a model."""
from __future__ import annotations

from atomzero.hf_backend import HFBackend
from atomzero.hf_chat import build_parser, reply


class FakeBackend:
    max_new = 16

    def __init__(self):
        self.calls = []

    def chat(self, messages, **kwargs):
        self.calls.append((messages, kwargs))
        return "model answer"


def test_parser_defaults() -> None:
    args = build_parser().parse_args([])
    assert args.model == "byjameson/atom-zero-1.5b"
    assert args.adapter == ""
    assert args.prompt == ""
    assert not hasattr(args, "safety_router")


def test_reply_calls_the_model() -> None:
    backend = FakeBackend()
    messages = [{"role": "user", "content": "hello"}]
    assert reply(backend, messages) == "model answer"
    assert backend.calls[-1][0] == messages
    assert backend.calls[-1][1]["max_new"] == 16


def test_backend_stores_the_adapter_dir() -> None:
    assert HFBackend("unused", adapter_dir="adapter").adapter_dir == "adapter"
    assert HFBackend("unused").adapter_dir == ""
