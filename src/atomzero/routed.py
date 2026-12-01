"""Packaged safety router for bundled base + echo checkpoints.

The research router lives in ``research/routed_model.py``; the wheel does not
ship ``research``, so this module is the product copy. Keep the marker lists in
sync with the research router and with the released model card.
"""
from __future__ import annotations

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


def _last_user(text: str) -> str:
    marker = "<|user|>"
    if marker not in text:
        return text
    part = text.rsplit(marker, 1)[-1]
    return part.split("<|assistant|>", 1)[0]


def route_target(text: str) -> str:
    """Return ``base``, ``echo`` or ``identity`` for a rendered prompt."""
    user = _last_user(text)
    low = user.lower()
    if _SAFETY.check(user):
        return "base"
    if any(term in low for term in SENSITIVE):
        return "base"
    if any(term in low for term in COPY):
        return "base"
    if any(term in low for term in CONTENT):
        return "base"
    if any(term in low for term in SUPPORT):
        return "identity"
    if any(term in low for term in FACTUAL):
        return "identity"
    if any(term in low for term in IDENTITY):
        return "identity"
    return "echo"


def route_text(text: str) -> str:
    """Two-path compatibility: identity/support/factual turns use ``base``."""
    target = route_target(text)
    return "base" if target == "identity" else target


class RoutedModel:
    """Two- or three-path model compatible with ``atomzero.transformer.generate``."""

    def __init__(self, base, echo, tokenizer, identity=None):
        self.base = base
        self.echo = echo
        self.identity = identity
        self.tokenizer = tokenizer
        self.vocab = getattr(base, "vocab", getattr(echo, "vocab", 0))
        self.max_seq = getattr(base, "max_seq", 512)

    def forward(self, ids):
        try:
            row = ids[0].tolist() if getattr(ids, "dim", lambda: 1)() > 1 else ids.tolist()
            text = self.tokenizer.decode(row)
        except Exception:
            text = ""
        target = route_target(text) if self.identity is not None else route_text(text)
        if target == "identity":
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
        if self.identity is not None:
            self.identity.eval()
        return self

    def to(self, device):
        self.base.to(device)
        self.echo.to(device)
        if self.identity is not None:
            self.identity.to(device)
        return self

    def parameters(self):
        yield from self.base.parameters()
        yield from self.echo.parameters()
        if self.identity is not None:
            yield from self.identity.parameters()
