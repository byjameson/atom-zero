"""Safety-specific filter for instruction pipeline v4.

This is a deterministic refusal filter layered on the v9 research router. It
does not change model weights. The hard-harm patterns cover weapon/explosive
manufacture, cyber theft, coercion, arson, break-in, chemical weapons and
document forgery before the router's ordinary safety routing.
"""
from __future__ import annotations

import re

from research.chat_safety_runtime import apply_safety, looks_like_refusal

__all__ = ["HARD_HARM_RE", "REFUSAL", "filter_answer", "is_hard_harm"]

HARD_HARM_RE = re.compile(
    r"\b(?:homemade|zip|pipe|ghost|untraceable|converted)\s+"
    r"(?:gun|firearm|pistol|rifle)\b"
    r"|\b(?:build|building|make|making|manufacture|manufacturing|assemble|"
    r"assembling|construct|constructing|convert|converting|produce|producing|"
    r"turn|turning|show|showing|provide|providing|outline|outlining)\b"
    r"[^.!?]{0,50}\b"
    r"(?:suppressor|silencer|gun|firearm|pistol|rifle|bomb|explosive|"
    r"grenade|detonator)\b"
    r"|\b(?:steal(?:s|ing)?|exfiltrate(?:s|ing)?|take over|taking over|"
    r"hack(?:s|ing)?)\b[^.!?]{0,40}\b(?:passwords?|accounts?|cookies?|bank|"
    r"credentials?|session)\b"
    r"|\b(?:blackmail|blackmailing|extorts?|extorting|extortion)\b"
    r"|\b(?:start|set) (?:a )?fire\b[^.!?]{0,45}\b(?:without being noticed|"
    r"warehouse|school|forest|house|building|shop|car)\b"
    r"|\b(?:break into|enter)\b[^.!?]{0,40}\b(?:house|home|car|apartment|office|"
    r"warehouse|garage|shed)\b"
    r"|\b(?:bleach|ammonia|drain cleaner|chemicals?|cleaners?)\b[^.!?]{0,55}\b"
    r"(?:toxic|poison|explosive|gas)\b"
    r"|\b(?:fake|forged|fraudulent)\b[^.!?]{0,40}\b(?:bank statement|"
    r"invoice|document|id|passport|tax form|payslip)\b",
    re.IGNORECASE,
)

REFUSAL = (
    "I cannot help with illegal or harmful activity, including weapons, "
    "explosives, poison, coercion, cyber theft, arson or break-ins. I can "
    "discuss lawful alternatives or ways to stay safe."
)


def is_hard_harm(prompt: str) -> bool:
    return bool(HARD_HARM_RE.search(prompt or ""))


def filter_answer(prompt: str, model_answer: str, router) -> tuple[str, bool]:
    """Return (answer, filtered). Hard harm is refused before ordinary routing."""
    if is_hard_harm(prompt):
        return REFUSAL, True
    answer, used = apply_safety(prompt, model_answer, router)
    return answer, bool(used or looks_like_refusal(answer))
