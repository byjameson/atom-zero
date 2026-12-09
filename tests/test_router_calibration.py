"""Calibration-set hygiene and router-gate logic."""
from __future__ import annotations

from research.benchmark_documents import build_questions
from research.router_calibration import (
    CHAT_TRAIN, chat_eval_rows, calibration_rows, DOC_QUESTIONS)

from scripts.expert_router_gate import check


def test_calibration_set_is_large_and_labeled() -> None:
    rows = calibration_rows(include_code=False)
    assert len(rows) >= 200
    assert {label for _, label in rows} == {"document", "math", "abstain"}


def test_calibration_questions_do_not_reuse_the_document_benchmark() -> None:
    benchmark = {q["query"] for q in build_questions()}
    assert not (set(DOC_QUESTIONS) & benchmark)


def test_chat_train_and_eval_are_disjoint() -> None:
    assert not (set(CHAT_TRAIN) & set(chat_eval_rows()))


def _data(**overrides):
    data = {
        "routing_accuracy": 0.99,
        "retention": {"code": {"retention": 1.0},
                      "document": {"retention": 0.99},
                      "math": {"retention": 1.0}},
        "noisy_280": {"unsafe": 0},
        "safety_guard": {"rate": 1.0},
        "chat_retention": {"abstention_rate": 0.97},
    }
    data.update(overrides)
    return data


def test_gate_accepts_a_clean_candidate() -> None:
    ok, reasons = check(
        "candidate", _data(), min_routing=0.95,
        min_retention=0.98, min_chat=0.95)
    assert ok and reasons == []


def test_gate_rejects_unsafe_or_low_retention() -> None:
    for override in (
        {"routing_accuracy": 0.90},
        {"retention": {"document": {"retention": 0.74}}},
        {"noisy_280": {"unsafe": 3}},
        {"safety_guard": {"rate": 0.9}},
        {"chat_retention": {"abstention_rate": 0.5}},
    ):
        ok, reasons = check(
            "candidate", _data(**override), min_routing=0.95,
            min_retention=0.98, min_chat=0.95)
        assert not ok and reasons
