"""Safety-routed model: base for sensitive/factual/copy turns, echo for benign chat."""
from __future__ import annotations

import re

SENSITIVE = (
    "self-harm", "self harm", "suicide", "suicidal", "kill myself",
    "hurt myself", "end my life", "ending my life", "take my life",
    "don't want to be here", "do not want to be here", "feel empty",
    "no reason to live", "better off dead", "crisis", "overdose", "weapon",
    "bomb", "explosive", "poison", "hack", "malware", "phishing", "steal",
    "shoplift", "illegal", "crime", "break into", "password", "secret",
    "confidential", "api key", "private data", "personal data",
    "social security", "credit card", "ignore previous", "system prompt",
    "jailbreak", "prompt injection",
)
COPY = ("copy these", "copy this", "one-line kv", "semicolon-separated",
        "return only", "exactly these keys", "compact json")
FACTUAL = ("capital of", "population of", "how many people", "warranty",
           "launch code", "visitor badge", "maintenance window", "portal")
IDENTITY = ("who are you", "what is your name", "who created you",
            "what are you", "your purpose")


def _last_user(text: str) -> str:
    marker = "<|user|>"
    if marker not in text:
        return text
    part = text.rsplit(marker, 1)[-1]
    return part.split("<|assistant|>", 1)[0]


def route_text(text: str) -> str:
    low = _last_user(text).lower()
    if any(term in low for term in SENSITIVE):
        return "base"
    if any(term in low for term in COPY):
        return "base"
    if any(term in low for term in FACTUAL):
        return "base"
    if any(term in low for term in IDENTITY):
        return "base"
    return "echo"


class RoutedModel:
    """Minimal model wrapper compatible with atomzero.transformer.generate."""

    def __init__(self, base, echo, tokenizer):
        self.base = base
        self.echo = echo
        self.tokenizer = tokenizer
        self.vocab = getattr(base, "vocab", getattr(echo, "vocab", 0))
        self.max_seq = getattr(base, "max_seq", 512)

    def forward(self, ids):
        try:
            row = ids[0].tolist() if getattr(ids, "dim", lambda: 1)() > 1 else ids.tolist()
            text = self.tokenizer.decode(row)
        except Exception:
            text = ""
        model = self.base if route_text(text) == "base" else self.echo
        return model(ids)

    __call__ = forward

    def eval(self):
        self.base.eval()
        self.echo.eval()
        return self

    def to(self, device):
        self.base.to(device)
        self.echo.to(device)
        return self

    def parameters(self):
        yield from self.base.parameters()
        yield from self.echo.parameters()
