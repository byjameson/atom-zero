from buggy import evaluate_rpn


def test_add_then_multiply():
    assert evaluate_rpn(["2", "1", "+", "3", "*"]) == 9


def test_integer_division_then_add():
    assert evaluate_rpn(["4", "13", "5", "/", "+"]) == 6


def test_subtraction_order():
    assert evaluate_rpn(["10", "3", "-"]) == 7


def test_single_number():
    assert evaluate_rpn(["7"]) == 7


def test_long_expression():
    assert evaluate_rpn(["5", "1", "2", "+", "4", "*", "+", "3", "-"]) == 14
