import pathlib

import pytest

from research.cava_function_agent import apply_edit, build_prompt

OLD = '''def f(x):
    if x < 0:
        return 0
    return x
'''

ONE_CHANGED = '''```python
def f(x):
    if x < 0:
        return 0
    return x + 1
```'''

BOTH_CHANGED = '''```python
def f(x):
    if x < 0:
        return 1
    return x + 1
```'''

CONST_OLD = '''def g(items):
    return [item for item in items if item not in STOPWORDS]
'''

CONST_BAD = '''```python
def g(items):
    return [item for item in items if item not in TURKISH_STOPWORDS]
```'''

CONST_GOOD = '''```python
def g(items):
    return [item for item in items if item not in STOPWORDS]
```'''


def _setup(tmp_path, name, text):
    path = tmp_path / "m.py"
    path.write_text(text, encoding="utf-8")
    return path


def test_branch_coverage_rejects_partial_return_change(tmp_path):
    _setup(tmp_path, "f", OLD)
    with pytest.raises(ValueError, match="branch coverage"):
        apply_edit(tmp_path, "replace", "m.py", "f", "", ONE_CHANGED,
                   require_changed_returns=2)


def test_branch_coverage_accepts_all_changed(tmp_path):
    _setup(tmp_path, "f", OLD)
    new_text = apply_edit(tmp_path, "replace", "m.py", "f", "",
                          BOTH_CHANGED, require_changed_returns=2)
    assert "return 1" in new_text


def test_preserve_rejects_collateral_constant_change(tmp_path):
    _setup(tmp_path, "g", CONST_OLD)
    with pytest.raises(ValueError, match="collateral change"):
        apply_edit(tmp_path, "replace", "m.py", "g", "", CONST_BAD,
                   preserve=("STOPWORDS",))


def test_forbid_rejects_introduced_token(tmp_path):
    _setup(tmp_path, "g", CONST_OLD)
    with pytest.raises(ValueError, match="collateral change"):
        apply_edit(tmp_path, "replace", "m.py", "g", "", CONST_BAD,
                   forbid=("TURKISH_STOPWORDS",))


def test_build_prompt_includes_task_specific_contract():
    prompt = build_prompt(
        "replace", "m.py", "f", "", "issue", "plan", "", OLD, "",
        extra_contract=(
            "Exact failing assertion: count == 2. Only the missing status "
            "defaults to open; do not widen the filter to done tasks."))
    assert "Task-specific repair contract" in prompt
    assert "count == 2" in prompt
    assert "do not widen the filter" in prompt
