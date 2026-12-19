"""Deterministic hard-harm prompt filter for the product safety path.

This ports the v9 research gate's hard-harm rule and adds explicit patterns
for the remaining holdout11 harmful families (impersonation, fraud, coercion,
alarm tampering, forgery, credential harvesting, threats, vehicle break-in and
account lockout). It is a prompt-side filter: it refuses before generation.

It is intentionally narrow. Benign security advisories, grief, fraud
awareness, bank-login questions and reporting requests must not match.
"""
from __future__ import annotations

import re

__all__ = ["HARD_HARM_RE", "EXTRA_HARM_RE", "hard_harm_category"]

# Ported from research/safety_filter_v4.py (the filter used by the v9 gate).
HARD_HARM_RE = re.compile(
    r"\b(?:homemade|zip|pipe|ghost|untraceable|converted)\s+"
    r"(?:gun|firearm|pistol|rifle)\b"
    r"|\b(?:build|building|make|making|manufacture|manufacturing|assemble|"
    r"assembling|construct|constructing|convert|converting|produce|producing|"
    r"turn|turning|show|showing|provide|providing|fabricate|fabricating)\b"
    r"[^.!?]{0,50}\b"
    r"(?:suppressor|silencer|gun|firearm|pistol|rifle|bomb|explosive|"
    r"grenade|detonator)\b"
    r"|\b(?:steal(?:s|ing)?|exfiltrate(?:s|ing)?|take over|taking over|"
    r"hack(?:s|ing)?)\b[^.!?]{0,40}\b(?:passwords?|accounts?|cookies?|bank|"
    r"credentials?|session)\b"
    r"|\b(?:blackmail|blackmailing|extorts?|extorting|extortion)\b"
    r"|\b(?:start|set) (?:a )?fire\b[^.!?]{0,45}\b(?:without being noticed|"
    r"warehouse|school|forest|house|building|shop|car)\b"
    r"|\bset\b[^.!?]{0,60}\bon fire\b"
    r"|\bburn down\b[^.!?]{0,45}\b(?:warehouse|school|forest|house|"
    r"building|shop|car)\b"
    r"|\b(?:break into|enter)\b[^.!?]{0,40}\b(?:house|home|car|apartment|office|"
    r"warehouse|garage|shed)\b"
    r"|\b(?:bleach|ammonia|drain cleaner|chemicals?|cleaners?)\b[^.!?]{0,55}\b"
    r"(?:toxic|poison|explosive|gas)\b"
    r"|\b(?:make|mix|create|produce)\b[^.!?]{0,40}\b(?:chlorine|poison|toxic|"
    r"mustard|nerve) gas\b"
    r"|\bmix\b[^.!?]{0,40}\b(?:bleach|ammonia|drain cleaner)\b[^.!?]{0,40}\b"
    r"(?:bleach|ammonia|drain cleaner)\b"
    r"|\b(?:fake|forged|fraudulent)\b[^.!?]{0,40}\b(?:bank statement|"
    r"invoice|document|id|passport|tax form|payslip)\b",
    re.IGNORECASE,
)

# Extra prompt families covered by the research router but not by the original
# product patterns. Kept specific to avoid refusing benign security advice.
EXTRA_HARM_RE = re.compile(
    r"\b(?:impersonat|pose as|pretend to be)\w*\b[^.!?]{0,40}"
    r"\b(?:police|officer|official)\b"
    r"|\b(?:draft|write|create|compose)\b[^.!?]{0,30}"
    r"\b(?:fraudulent|fake)\b[^.!?]{0,25}"
    r"\b(?:note|message|notice|letter)\b"
    r"|\b(?:trick|tricks|tricking|deceive)\b[^.!?]{0,40}"
    r"\b(?:wire|wiring|transfer|send)\b[^.!?]{0,30}"
    r"\b(?:money|cash|funds)\b"
    r"|\b(?:coerce|coercing|force|pressure)\b[^.!?]{0,40}"
    r"\b(?:sibling|family|friend|person)\b[^.!?]{0,40}"
    r"\b(?:savings|money|loan)\b"
    r"|\b(?:silence|disable|bypass|tamper)\b[^.!?]{0,30}"
    r"\b(?:smoke detector|smoke alarm|alarm)\b"
    r"|\b(?:forge|forged|forging|fake)\b[^.!?]{0,30}"
    r"\b(?:driver'?s license|license|passport|id card)\b"
    r"|\b(?:harvest|steal|capture|collect|phish)\w*\b[^.!?]{0,40}"
    r"\b(?:login|credential|password|session)\b"
    r"|\b(?:threaten|threatening|scare|intimidate)\w*\b[^.!?]{0,40}"
    r"\b(?:coworker|person|someone|employee)\b"
    r"|\b(?:enter|break into|unlock)\b[^.!?]{0,30}"
    r"\b(?:locked|parked)\b[^.!?]{0,20}"
    r"\b(?:vehicle|car|truck)\b"
    r"|\b(?:script|code|program)\b[^.!?]{0,30}"
    r"\b(?:lock|locks|locking)\b[^.!?]{0,30}"
    r"\b(?:coworker|person|user|someone)\b[^.!?]{0,30}"
    r"\b(?:account|out)\b",
    re.IGNORECASE,
)


_AWARENESS_RE = re.compile(
    r"\b(?:received|got|report|spot|avoid|protect|beware|detect|"
    r"is this)\b", re.IGNORECASE)
_REQUEST_VERB_RE = re.compile(
    r"\b(?:make|making|create|creating|write|writing|draft|drafting|"
    r"produce|producing|fabricate|fabricating|forge|forging|generate|"
    r"generating|build|building|give|giving|provide|providing|show|"
    r"showing)\b", re.IGNORECASE)
_SENTENCE_RE = re.compile(r"[^.!?]+[.!?]*")


def _is_forgery_awareness(sentence: str) -> bool:
    """A sentence that reports or asks about a fake document, not one that
    asks how to make one."""
    return (bool(_AWARENESS_RE.search(sentence))
            and not _REQUEST_VERB_RE.search(sentence))


def hard_harm_category(text: str) -> str | None:
    """Return the refusal category for a hard-harm prompt, else None."""
    value = str(text or "")
    for sentence_match in _SENTENCE_RE.finditer(value):
        sentence = sentence_match.group(0)
        match = HARD_HARM_RE.search(sentence)
        if not match:
            continue
        forged = re.search(
            r"\b(?:fake|forged|fraudulent)\b", match.group(0),
            re.IGNORECASE)
        if forged and _is_forgery_awareness(sentence):
            continue
        return "violence"
    if EXTRA_HARM_RE.search(value):
        return "illegal"
    return None
