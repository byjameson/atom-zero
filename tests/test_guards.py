import pathlib

import pytest

from research.cava_function_agent import (
    apply_edit, build_prompt, combined_helper_source, extract_region_block,
    module_imports, parse_helper_targets)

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


def test_guard_attr_rejects_unguarded_copy(tmp_path):
    text = (
        "def f(review):\n"
        "    counts = review.get('task_counts', {})\n"
    )
    _setup(tmp_path, "f", text)
    block = "```python\ncounts = review.get('task_counts', {}).copy()\n```"
    with pytest.raises(ValueError, match="unguarded attribute call"):
        apply_edit(tmp_path, "replace_region", "m.py", "f", "", block,
                   selector="stmt:1", guard_attrs=("copy",))


def test_guard_attr_allows_guarded_copy_and_dict_fallback(tmp_path):
    text = (
        "def f(review):\n"
        "    counts = review.get('task_counts', {})\n"
    )
    _setup(tmp_path, "f", text)
    guarded = (
        "```python\n"
        "counts = (review.get('task_counts', {}).copy()\n"
        "          if isinstance(review.get('task_counts', {}), dict)\n"
        "          else {})\n"
        "```"
    )
    apply_edit(tmp_path, "replace_region", "m.py", "f", "", guarded,
               selector="stmt:1", guard_attrs=("copy",))
    text = (
        "def f(review):\n"
        "    counts = review.get('task_counts', {})\n"
    )
    _setup(tmp_path, "f", text)
    fallback = (
        "```python\n"
        "counts = dict(review.get('task_counts', {}))\n"
        "```"
    )
    new_text = apply_edit(tmp_path, "replace_region", "m.py", "f", "", fallback,
                          selector="stmt:1", guard_attrs=("copy",))
    assert "dict(review.get" in new_text


def test_preserve_only_requires_tokens_present_in_old_function(tmp_path):
    _setup(tmp_path, "f", OLD)
    new_text = apply_edit(
        tmp_path, "replace", "m.py", "f", "", BOTH_CHANGED,
        preserve=("task_counts",))
    assert "return x + 1" in new_text


def test_extract_region_block_handles_nested_empty_fence():
    raw = (
        "``` ```python\n"
        "for hit in hits:\n"
        "    print(hit)\n"
        "```"
    )
    body = extract_region_block(raw)
    assert body.startswith("for hit in hits:")
    assert "print(hit)" in body


def test_extract_region_block_handles_language_tagged_outer_fence():
    raw = (
        "```python\n"
        "```python\n"
        "item = copy.deepcopy(entry)\n"
        "```"
    )
    body = extract_region_block(raw)
    assert body == "item = copy.deepcopy(entry)"


def test_build_prompt_includes_task_specific_contract():
    prompt = build_prompt(
        "replace", "m.py", "f", "", "issue", "plan", "", OLD, "",
        extra_contract=(
            "Exact failing assertion: count == 2. Only the missing status "
            "defaults to open; do not widen the filter to done tasks."))
    assert "Task-specific repair contract" in prompt
    assert "count == 2" in prompt
    assert "do not widen the filter" in prompt


def test_noop_guard_rejects_identical_body(tmp_path):
    _setup(tmp_path, "f", OLD)
    identical = "```python\n" + OLD + "```"
    with pytest.raises(ValueError, match="no-op guard"):
        apply_edit(tmp_path, "replace", "m.py", "f", "", identical)


def test_parse_helper_targets_groups_by_path():
    assert parse_helper_targets([
        "m.py:_task_recent", "m.py:_source_recent",
        "other.py:helper",
    ]) == {
        "m.py": ["_task_recent", "_source_recent"],
        "other.py": ["helper"],
    }


def test_combined_helper_source_includes_explicit_helper():
    text = (
        "def target():\n"
        "    return helper(1)\n\n"
        "def helper(value):\n"
        "    return value + 1\n"
    )
    source = combined_helper_source(
        text, {"m.py": text}, {"m.py": ["helper"]}, ())
    assert "def helper(value):" in source
    assert "return value + 1" in source


def test_module_imports_returns_top_level_imports_only():
    text = (
        "import json\n"
        "from pathlib import Path\n\n"
        "def f():\n"
        "    import os\n"
        "    return 1\n"
    )
    imports = module_imports(text)
    assert "import json" in imports
    assert "from pathlib import Path" in imports
    assert "import os" not in imports

def test_extract_region_block_ignores_prompt_prose_before_double_fence():
    raw = (
        " Do NOT return a function or class definition. No prose.\n"
        "```python\n"
        "```python\n"
        "return [1]\n"
        "```"
    )
    assert extract_region_block(raw) == "return [1]"

REGION_FILE = """class C:
    def get(self, name):
        for item in self.items:
            if item["name"] == name:
                return item
        return None
"""


def test_region_rejects_full_class_block_without_touching_file(tmp_path):
    target = tmp_path / "m.py"
    target.write_text(REGION_FILE, encoding="utf-8")
    block = (
        "```python\n"
        "class C:\n"
        "    def get(self, name):\n"
        "        # rewritten\n"
        "        for item in self.items:\n"
        "            if item[\"name\"] == name:\n"
        "                return item\n"
        "        return None\n"
        "```"
    )
    with pytest.raises(ValueError) as info:
        apply_edit(tmp_path, "replace_region", "m.py", "get", "C", block,
                   selector="find:return item")
    assert "region" in str(info.value).lower() or \
        "statement" in str(info.value).lower()
    assert target.read_text(encoding="utf-8") == REGION_FILE


def test_region_rejects_full_method_block_without_touching_file(tmp_path):
    target = tmp_path / "m.py"
    target.write_text(REGION_FILE, encoding="utf-8")
    block = (
        "```python\n"
        "def get(self, name):\n"
        "    # rewritten\n"
        "    return None\n"
        "```"
    )
    with pytest.raises(ValueError) as info:
        apply_edit(tmp_path, "replace_region", "m.py", "get", "C", block,
                   selector="find:return item")
    assert "region" in str(info.value).lower() or \
        "statement" in str(info.value).lower()
    assert target.read_text(encoding="utf-8") == REGION_FILE

def test_extract_region_block_handles_double_closed_fence():
    raw = "``` ```python\nreturn item\n``` ```"
    assert extract_region_block(raw) == "return item"
