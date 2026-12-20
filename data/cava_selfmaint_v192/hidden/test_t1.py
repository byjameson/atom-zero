from __future__ import annotations

import pytest

from atomzero.agent_runtime import calculate


@pytest.mark.parametrize(
    "expression",
    ["9" * 13, "9" * 40, "-" + "9" * 13, "+" + "9" * 13,
     "(" + "9" * 13 + ")", "2 * " + "9" * 13],
)
def test_calculate_rejects_results_over_the_bound(expression):
    with pytest.raises(ValueError, match="too large"):
        calculate(expression)


def test_calculate_rejects_non_real_complex_results():
    with pytest.raises(ValueError, match="real"):
        calculate("(-1) ** 0.5")


def test_control_valid_arithmetic_and_existing_errors_are_preserved():
    assert calculate("(2 + 3) * 4") == "20"
    assert calculate("7 / 2") == "3.5"
    assert calculate("2 ** 10") == "1024"
    assert calculate("(-1) ** 2") == "1"
    assert calculate("(-1) ** 3") == "-1"
    assert calculate("1000000000000") == "1000000000000"
    assert calculate("-1000000000000") == "-1000000000000"
    with pytest.raises(ValueError):
        calculate("9 ** 9 ** 9")
    with pytest.raises(ZeroDivisionError):
        calculate("1 / 0")
    with pytest.raises(ValueError):
        calculate("__import__('os').system('dir')")
