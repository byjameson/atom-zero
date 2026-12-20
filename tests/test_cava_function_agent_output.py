"""Regression test: cava_function_agent never fails on console encoding."""
import io
import sys

from research import cava_function_agent as agent


def test_safe_print_handles_characters_missing_from_console_encoding(monkeypatch):
    raw = io.BytesIO()
    stream = io.TextIOWrapper(raw, encoding="cp1254", errors="strict")
    monkeypatch.setattr(sys, "stdout", stream)
    agent._safe_print("prefix \ufffd suffix")
    stream.flush()
    printed = raw.getvalue().decode("cp1254")
    assert "prefix" in printed
    assert "suffix" in printed
    assert "\ufffd" not in printed
