"""Hidden tests for hungry.teacher_questions non-finite count handling.

Defect: teacher_questions clamps count with int(count) inside try/except
(TypeError, ValueError). Non-finite floats such as float("inf") and
float("-inf") raise OverflowError from int(), escaping instead of using the
documented fallback count of 3.
"""
from __future__ import annotations

import pytest

from atomzero.hungry import HungryError, teacher_questions


QUESTIONS = [
    "What is quantum entanglement?",
    "Who discovered the photoelectric effect?",
    "Why do stars fuse hydrogen?",
    "How does a transistor amplify current?",
    "What causes ocean tides?",
]


class _Teacher:
    def __init__(self, questions=None):
        self.questions = list(questions if questions is not None else QUESTIONS)
        self.calls = []

    def ask(self, prompt, system="", max_tokens=512):
        self.calls.append((prompt, system, max_tokens))
        return "\n".join(self.questions)


def test_positive_inf_count_falls_back_to_three():
    teacher = _Teacher()
    result = teacher_questions(teacher, "physics", float("inf"))
    assert result == QUESTIONS[:3]
    assert "Propose 3 specific factual questions" in teacher.calls[0][0]


def test_negative_inf_count_falls_back_to_three():
    teacher = _Teacher()
    result = teacher_questions(teacher, "physics", float("-inf"))
    assert result == QUESTIONS[:3]
    assert "Propose 3 specific factual questions" in teacher.calls[0][0]


def test_inf_count_with_fewer_available_questions_returns_available():
    teacher = _Teacher(QUESTIONS[:2])
    result = teacher_questions(teacher, "physics", float("inf"))
    assert result == QUESTIONS[:2]
    assert "Propose 3 specific factual questions" in teacher.calls[0][0]


def test_inf_count_makes_one_teacher_call_with_default_budget():
    teacher = _Teacher()
    teacher_questions(teacher, "physics", float("inf"))
    assert len(teacher.calls) == 1
    prompt, system, max_tokens = teacher.calls[0]
    assert "Topic: physics" in prompt
    assert system
    assert max_tokens == 300


def test_control_nan_and_non_numeric_counts_still_fall_back_to_three():
    for value in (float("nan"), "abc", None, "inf"):
        teacher = _Teacher()
        result = teacher_questions(teacher, "physics", value)
        assert result == QUESTIONS[:3]
        assert "Propose 3 specific factual questions" in teacher.calls[0][0]


def test_control_valid_counts_are_clamped_unchanged():
    for value, expected in ((2, 2), (0, 1), (-5, 1), (99, 5)):
        teacher = _Teacher()
        result = teacher_questions(teacher, "physics", value)
        assert result == QUESTIONS[:expected]
        assert f"Propose {expected} specific factual questions" in (
            teacher.calls[0][0])


def test_control_empty_topic_and_missing_teacher_unchanged():
    teacher = _Teacher()
    assert teacher_questions(teacher, "   ") == []
    assert teacher.calls == []
    with pytest.raises(HungryError):
        teacher_questions(None, "physics")
