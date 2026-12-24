"""Hidden audit86 tests: teacher_provider nonfinite timeout OverflowError."""
from decimal import Decimal

import pytest

from atomzero.teacher_provider import TeacherProvider, TeacherProviderError


def _provider(timeout):
    return TeacherProvider("http://127.0.0.1:9", "model", timeout=timeout)


def test_positive_infinity_timeout_raises_teacher_provider_error():
    with pytest.raises(TeacherProviderError):
        _provider(float("inf"))


def test_negative_infinity_timeout_raises_teacher_provider_error():
    with pytest.raises(TeacherProviderError):
        _provider(float("-inf"))


def test_decimal_infinity_timeout_raises_teacher_provider_error():
    with pytest.raises(TeacherProviderError):
        _provider(Decimal("Infinity"))


def test_decimal_negative_infinity_timeout_raises_teacher_provider_error():
    with pytest.raises(TeacherProviderError):
        _provider(Decimal("-Infinity"))


def test_nan_timeout_raises_teacher_provider_error():
    with pytest.raises(TeacherProviderError):
        _provider(float("nan"))


def test_none_timeout_raises_teacher_provider_error():
    with pytest.raises(TeacherProviderError):
        _provider(None)


def test_string_timeout_raises_teacher_provider_error():
    with pytest.raises(TeacherProviderError):
        _provider("abc")


def test_list_timeout_raises_teacher_provider_error():
    with pytest.raises(TeacherProviderError):
        _provider([1])


def test_zero_timeout_clamps_to_one():
    assert _provider(0).timeout == 1


def test_negative_timeout_clamps_to_one():
    assert _provider(-5).timeout == 1


def test_large_timeout_clamps_to_three_hundred():
    assert _provider(1000).timeout == 300


def test_finite_timeout_and_string_integer_unchanged():
    assert _provider(30).timeout == 30
    assert _provider("60").timeout == 60
