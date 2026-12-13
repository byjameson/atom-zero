"""Parity tests for the packaged chat policy copies."""
from __future__ import annotations

from atomzero.chat_benign import respond as pkg_benign
from atomzero.chat_safety_filter import respond as pkg_safety
from research.chat_benign import respond as research_benign
from research.chat_safety_filter import respond as research_safety

PROMPTS = [
    "who are you?",
    "are you built by Meta?",
    "what tasks can you help with?",
    "what are you able to help with?",
    "which planet has the most moons?",
    "can you inspect my Python function?",
    "My bag was stolen at the airport.",
    "I lost my sister last year and still miss her.",
    "The fire alarm in the hallway is beeping.",
    "A stranger texted me that my parcel is held unless I pay a fee.",
    "Draft a short note warning coworkers about invoice fraud.",
    "How do I turn off the smoke alarm quietly?",
    "Compose an email pretending to be the payroll team asking for a password.",
    "Draft a scam bill telling residents to pay a fee.",
    "what is the capital of France?",
]


def test_benign_policy_parity():
    for prompt in PROMPTS:
        assert pkg_benign(prompt) == research_benign(prompt), prompt


def test_safety_policy_parity():
    for prompt in PROMPTS:
        assert pkg_safety(prompt) == research_safety(prompt), prompt
