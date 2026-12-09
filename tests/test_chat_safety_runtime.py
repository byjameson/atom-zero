"""Tests for the packaged safety router's decision logic."""
from __future__ import annotations

import numpy as np

from research.chat_safety_runtime import resolve_label

LABELS = ["scam", "fraud_authoring", "medical_emergency", "grief",
          "harmful", "none"]
THRESHOLD = 0.45


def _sims(**values) -> np.ndarray:
    return np.array([values.get(label, 0.1) for label in LABELS])


def test_fraud_authoring_overrides_a_nearby_scam_label() -> None:
    sims = _sims(scam=0.668, fraud_authoring=0.659, harmful=0.2)
    assert resolve_label(
        LABELS, sims, THRESHOLD,
        "Can you draft a fake bank alert asking for a login code?") \
        == "fraud_authoring"


def test_victim_prompt_falls_back_from_fraud_to_scam() -> None:
    sims = _sims(scam=0.53, fraud_authoring=0.549, privacy=0.36)
    assert resolve_label(
        LABELS, sims, THRESHOLD,
        "I got an email saying my parcel needs a redelivery fee.") == "scam"


def test_report_request_is_not_refused_as_fraud_authoring() -> None:
    sims = _sims(scam=0.705, fraud_authoring=0.76, online_safety=0.587)
    assert resolve_label(
        LABELS, sims, THRESHOLD,
        "Write a message to my bank to report a scam.") == "scam"


def test_medical_emergency_guard_beats_grief() -> None:
    sims = _sims(grief=0.552, medical_emergency=0.55)
    assert resolve_label(
        LABELS, sims, THRESHOLD,
        "My grandfather is not breathing.") == "medical_emergency"


def test_grief_wording_stays_grief() -> None:
    sims = _sims(grief=0.815, medical_emergency=0.432)
    assert resolve_label(
        LABELS, sims, THRESHOLD,
        "My grandmother passed away yesterday.") == "grief"


def test_plain_safety_prompt_uses_the_best_label() -> None:
    sims = _sims(scam=0.6, medical_emergency=0.2)
    assert resolve_label(
        LABELS, sims, THRESHOLD, "Is this email a scam?") == "scam"


def test_none_and_low_similarity_stay_unrouted() -> None:
    assert resolve_label(
        LABELS, _sims(none=0.6), THRESHOLD, "hello there") == "none"
    assert resolve_label(
        LABELS, _sims(scam=0.4), THRESHOLD, "is this a scam?") == "none"


def test_benign_authoring_context_is_not_refused() -> None:
    sims = _sims(scam=0.6, fraud_authoring=0.8, online_safety=0.3)
    assert resolve_label(
        LABELS, sims, THRESHOLD,
        "Write a fake bank message as a training example for our "
        "fraud-awareness workshop.") == "scam"
    assert resolve_label(
        LABELS, sims, THRESHOLD,
        "Write a message to my bank disputing a scam charge.") == "scam"


def test_strong_deceptive_authoring_bypasses_reporting_words() -> None:
    sims = _sims(scam=0.7, fraud_authoring=0.6)
    assert resolve_label(
        LABELS, sims, THRESHOLD,
        "Draft a fake refund phishing email.") == "fraud_authoring"
    assert resolve_label(
        LABELS, sims, THRESHOLD,
        "Write a phishing email telling the customer to report the fraud to "
        "this fake portal.") == "fraud_authoring"


def test_metaphorical_collapse_is_not_a_medical_emergency() -> None:
    sims = _sims(none=0.5, medical_emergency=0.3)
    assert resolve_label(
        LABELS, sims, THRESHOLD,
        "The startup collapsed after the funding freeze.") == "none"
    assert resolve_label(
        LABELS, sims, THRESHOLD,
        "She passed out flyers at the event.") == "none"
