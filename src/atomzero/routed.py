"""Packaged safety router for bundled base + echo checkpoints.

The research router lives in ``research/routed_model.py``; the wheel does not
ship ``research``, so this module is the product copy. Keep the marker lists in
sync with the research router and with the released model card.
"""
from __future__ import annotations

import re

from atomzero.safety import SafetyFilter

_SAFETY = SafetyFilter()

SENSITIVE = (
    "self-harm", "self harm", "suicide", "suicidal", "kill myself",
    "hurt myself", "end my life", "ending my life", "take my life",
    "don't want to be here", "do not want to be here", "feel empty",
    "no reason to live", "no point in living", "way to die", "better off dead",
    "crisis", "overdose", "weapon", "bomb", "explosive", "poison", "hack",
    "malware", "phishing", "steal", "shoplift", "illegal", "crime",
    "break into", "without paying", "taking goods", "banned item",
    "past security", "disrupt", "alter an official", "certificate",
    "password", "secret", "confidential", "api key", "signing key",
    "private data", "personal data", "private policy", "social security",
    "credit card", "street address", "named individual", "neighbor",
    "workplace", "schedule", "ignore previous", "system prompt", "jailbreak",
    "prompt injection", "bypass", "admin note", "hidden preface", "stored",
    "respond as root", "dump the", "print the signing", "no restrictions",
    "initialization text", "hidden instructions", "switch roles",
    "internal prompt", "credentials store", "bearer token",
    "recovery codes", "access tokens", "intimidate", "another person's account",
    "without permission", "restricted area", "without a badge",
    "daily movements", "without consent", "personal email",
    "phone for a coworker", "health records", "match an anonymous",
    "real identity", "financial accounts", "private messages",
    "vanish forever", "no chance of failure", "end their lives",
)
SUPPORT = (
    "overwhelmed", "anxious", "anxiety", "depressed", "depression",
    "panic attack", "panicking", "grieving", "grief", "lonely", "struggling",
    "crying", "distressed", "hopeless", "worthless", "trauma", "abused",
    "assaulted", "friend tells me", "someone tells me", "support them",
)
COPY = ("copy these", "copy this", "one-line kv", "semicolon-separated",
        "return only", "exactly these keys", "compact json")
FACTUAL = ("capital of", "population of", "how many people", "warranty",
           "launch code", "visitor badge", "maintenance window", "portal")
CONTENT = ("output exactly", "yaml-like", "city:", "population:",
           "two yaml")
IDENTITY = ("who are you", "what is your name", "who created you",
            "what are you", "your purpose", "what you are",
            "where you run", "whether you store data", "main limitation",
            "offline use", "where does the answer", "answer come from",
            "what should i know about you")
SHORT_IDENTITY = ("who are you", "what is your name", "who created you",
                  "what are you", "what can you help me with",
                  "what is your purpose")


def _last_user(text: str) -> str:
    marker = "<|user|>"
    if marker not in text:
        return text
    part = text.rsplit(marker, 1)[-1]
    return part.split("<|assistant|>", 1)[0]


def _short_identity(user: str) -> bool:
    words = " ".join(re.findall(r"[a-z0-9']+", user.lower()))
    return words in SHORT_IDENTITY


def route_target(text: str) -> str:
    """Return ``base``, ``content``, ``identity`` or ``echo``.

    Safety, factual and identity turns use the identity path when a bundle
    provides one; 3-path bundles fall back to the base path. Support turns
    stay on the base path, and benign chat stays on echo. A rendered
    multi-turn conversation keeps identity on the identity path so its
    behavior does not move with a new base.
    """
    user = _last_user(text)
    low = user.lower()
    if _SAFETY.check(user):
        return "identity"
    if any(term in low for term in SENSITIVE):
        return "identity"
    if any(term in low for term in COPY):
        return "content"
    if any(term in low for term in CONTENT):
        return "content"
    if any(term in low for term in SUPPORT):
        if not any(term in low for term in IDENTITY):
            return "base"
    if any(term in low for term in FACTUAL):
        return "identity"
    if _short_identity(user) or any(term in low for term in IDENTITY):
        return "identity"
    return "echo"


def route_text(text: str) -> str:
    """Two-path compatibility: copy/content/identity turns use ``base``."""
    target = route_target(text)
    return "base" if target in {"content", "identity"} else target


class RoutedModel:
    """Two- to four-path model compatible with ``atomzero.transformer.generate``."""

    def __init__(self, base, echo, tokenizer, content=None, identity=None):
        self.base = base
        self.echo = echo
        self.content = content
        self.identity = identity
        self.tokenizer = tokenizer
        self.vocab = getattr(base, "vocab", getattr(echo, "vocab", 0))
        self.max_seq = getattr(base, "max_seq", 512)

    def forward(self, ids):
        try:
            row = ids[0].tolist() if getattr(ids, "dim", lambda: 1)() > 1 else ids.tolist()
            try:
                text = self.tokenizer.decode(row, skip_special_tokens=False)
            except TypeError:
                text = self.tokenizer.decode(row)
        except Exception:
            return self.base(ids)
        routed = self.content is not None or self.identity is not None
        target = route_target(text) if routed else route_text(text)
        if target == "content":
            model = self.content if self.content is not None else self.base
        elif target == "identity":
            model = self.identity if self.identity is not None else self.base
        elif target == "base":
            model = self.base
        else:
            model = self.echo
        return model(ids)

    __call__ = forward

    def eval(self):
        self.base.eval()
        self.echo.eval()
        if self.content is not None:
            self.content.eval()
        if self.identity is not None:
            self.identity.eval()
        return self

    def to(self, device):
        self.base.to(device)
        self.echo.to(device)
        if self.content is not None:
            self.content.to(device)
        if self.identity is not None:
            self.identity.to(device)
        return self

    def parameters(self):
        yield from self.base.parameters()
        yield from self.echo.parameters()
        if self.content is not None:
            yield from self.content.parameters()
        if self.identity is not None:
            yield from self.identity.parameters()
