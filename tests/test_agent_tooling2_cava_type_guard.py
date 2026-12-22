"""Hidden audit tests for cava_function_agent: boolean guard logic.

Self-contained CPU-only pytest module. Target repository location:
AUDIT_REPO env var (defaults to the main repo path; tests write only tmp_path).
"""
from __future__ import annotations

import ast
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

from research.cava_function_agent import (  # noqa: E402
    apply_edit,
    unguarded_attr_calls,
)


def _calls(source: str) -> list[str]:
    return unguarded_attr_calls(ast.parse(source), ("copy",))


SOURCE = (
    "def f(review):\n"
    "    counts = review.get(\"task_counts\", {})\n"
)


def _write(tmp_path: Path) -> Path:
    path = tmp_path / "m.py"
    path.write_text(SOURCE, encoding="utf-8")
    return path


def _block(body: str) -> str:
    return "```python\n" + body + "\n```"


def test_not_isinstance_body_not_guarded():
    source = "if not isinstance(x, dict):\n    x.copy()\n"
    assert _calls(source) == [".copy()"]


def test_not_hasattr_body_not_guarded():
    source = "if not hasattr(x, \"copy\"):\n    x.copy()\n"
    assert _calls(source) == [".copy()"]


def test_or_non_guard_body_not_guarded():
    source = "if isinstance(x, dict) or x.enabled:\n    x.copy()\n"
    assert _calls(source) == [".copy()"]


def test_ternary_negated_guard_not_allowed():
    source = "y = x.copy() if not isinstance(x, dict) else {}\n"
    assert _calls(source) == [".copy()"]


def test_apply_edit_rejects_negated_isinstance_guard(tmp_path):
    target = _write(tmp_path)
    before = target.read_text(encoding="utf-8")
    block = _block(
        "if not isinstance(review, dict):\n    review.copy()")
    with pytest.raises(ValueError, match="unguarded attribute call"):
        apply_edit(tmp_path, "replace_region", "m.py", "f", "", block,
                   selector="stmt:1", guard_attrs=("copy",))
    assert target.read_text(encoding="utf-8") == before


def test_apply_edit_rejects_or_condition_guard(tmp_path):
    target = _write(tmp_path)
    before = target.read_text(encoding="utf-8")
    block = _block(
        "if isinstance(review, dict) or review.enabled:\n"
        "    review.copy()")
    with pytest.raises(ValueError, match="unguarded attribute call"):
        apply_edit(tmp_path, "replace_region", "m.py", "f", "", block,
                   selector="stmt:1", guard_attrs=("copy",))
    assert target.read_text(encoding="utf-8") == before


def test_plain_isinstance_guard_allowed_control():
    source = "if isinstance(x, dict):\n    x.copy()\n"
    assert _calls(source) == []


def test_hasattr_guard_allowed_control():
    source = "if hasattr(x, \"copy\"):\n    x.copy()\n"
    assert _calls(source) == []


def test_and_isinstance_guard_allowed_control():
    source = (
        "if isinstance(x, dict) and x.get(\"k\"):\n"
        "    x.copy()\n"
    )
    assert _calls(source) == []


def test_and_isinstance_second_allowed_control():
    source = (
        "if x.get(\"k\") and isinstance(x, dict):\n"
        "    x.copy()\n"
    )
    assert _calls(source) == []


def test_unconditional_call_detected_control():
    assert _calls("x.copy()\n") == [".copy()"]


def test_apply_edit_accepts_guarded_block_control(tmp_path):
    _write(tmp_path)
    block = _block(
        "if isinstance(review, dict):\n    review.copy()")
    new_text = apply_edit(tmp_path, "replace_region", "m.py", "f", "", block,
                          selector="stmt:1", guard_attrs=("copy",))
    assert "isinstance(review, dict)" in new_text
