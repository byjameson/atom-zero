"""Hidden audit tests for cava_function_agent: signature shape guard.

Self-contained CPU-only pytest module. Target repository location:
AUDIT_REPO env var (defaults to the main repo path; tests write only tmp_path).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True

REPO = Path(os.environ.get(
    "AUDIT_REPO",
    r"C:\Users\biris\Desktop\opencode\ai gelistir\atom-zero-clean",
)).resolve()
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import pytest  # noqa: E402

from research.cava_function_agent import apply_edit, shape_problems  # noqa: E402


def _block(code: str) -> str:
    return "```python\n" + code + "\n```"


def _write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "m.py"
    path.write_text(text, encoding="utf-8")
    return path


def test_shape_flags_dropped_varargs():
    old = "def f(a, *args):\n    return a\n"
    new = "def f(a):\n    return a\n"
    assert "signature changed" in shape_problems(old, new, "f")


def test_shape_flags_dropped_kwargs():
    old = "def f(a, **kwargs):\n    return a\n"
    new = "def f(a):\n    return a\n"
    assert "signature changed" in shape_problems(old, new, "f")


def test_shape_flags_renamed_varargs():
    old = "def f(a, *args):\n    return a\n"
    new = "def f(a, *rest):\n    return a\n"
    assert "signature changed" in shape_problems(old, new, "f")


def test_shape_flags_added_varargs():
    old = "def f(a):\n    return a\n"
    new = "def f(a, *args):\n    return a\n"
    assert "signature changed" in shape_problems(old, new, "f")


def test_shape_flags_changed_positional_default():
    old = "def f(a=1):\n    return a\n"
    new = "def f(a=2):\n    return a\n"
    assert "signature changed" in shape_problems(old, new, "f")


def test_shape_flags_changed_kwonly_default():
    old = "def f(a, *, flag=True):\n    return a\n"
    new = "def f(a, *, flag=False):\n    return a\n"
    assert "signature changed" in shape_problems(old, new, "f")


def test_apply_edit_rejects_dropped_varargs(tmp_path):
    target = _write(tmp_path, "def f(a, *args):\n    return a\n")
    before = target.read_text(encoding="utf-8")
    with pytest.raises(ValueError, match="signature changed"):
        apply_edit(tmp_path, "replace", "m.py", "f", "",
                   _block("def f(a):\n    return a"))
    assert target.read_text(encoding="utf-8") == before


def test_apply_edit_rejects_changed_default(tmp_path):
    target = _write(tmp_path, "def f(a=1):\n    return a\n")
    before = target.read_text(encoding="utf-8")
    with pytest.raises(ValueError, match="signature changed"):
        apply_edit(tmp_path, "replace", "m.py", "f", "",
                   _block("def f(a=2):\n    return a"))
    assert target.read_text(encoding="utf-8") == before


def test_apply_edit_rejects_changed_kwonly_default(tmp_path):
    target = _write(tmp_path, "def f(a, *, flag=True):\n    return a\n")
    before = target.read_text(encoding="utf-8")
    with pytest.raises(ValueError, match="signature changed"):
        apply_edit(tmp_path, "replace", "m.py", "f", "",
                   _block("def f(a, *, flag=False):\n    return a"))
    assert target.read_text(encoding="utf-8") == before


def test_shape_allows_body_change_same_signature_control():
    old = "def f(a, *args):\n    return a\n"
    new = "def f(a, *args):\n    return a + 1\n"
    assert shape_problems(old, new, "f") == []


def test_apply_edit_allows_same_signature_control(tmp_path):
    _write(tmp_path, "def f(a=1):\n    return a\n")
    new_text = apply_edit(tmp_path, "replace", "m.py", "f", "",
                          _block("def f(a=1):\n    return a + 1"))
    assert "return a + 1" in new_text
