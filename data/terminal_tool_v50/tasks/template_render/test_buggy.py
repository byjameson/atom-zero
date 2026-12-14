import pytest

from buggy import template_render


def test_single_placeholder():
    assert template_render("Hi {name}!", {"name": "Ada"}) == "Hi Ada!"


def test_repeated_placeholder():
    assert template_render("{x} + {x} = {y}", {"x": 2, "y": 4}) == "2 + 2 = 4"


def test_no_placeholders():
    assert template_render("no slots", {}) == "no slots"


def test_missing_key_rejected():
    with pytest.raises(KeyError):
        template_render("Hi {name}", {})


def test_unclosed_placeholder_rejected():
    with pytest.raises(ValueError):
        template_render("{oops", {})
