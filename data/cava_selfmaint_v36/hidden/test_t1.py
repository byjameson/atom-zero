import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from research.cava_function_agent import apply_edit

SRC = '''class C:
    def get(self, name):
        for item in self.items:
            if item["name"] == name:
                return item
        return None
'''


def _workspace(tmp_path):
    target = tmp_path / "m.py"
    target.write_text(SRC, encoding="utf-8")
    return target


def test_region_rejects_full_class_block(tmp_path):
    target = _workspace(tmp_path)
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
    message = str(info.value).lower()
    assert "region" in message or "statement" in message
    assert target.read_text(encoding="utf-8") == SRC


def test_region_rejects_full_method_block(tmp_path):
    target = _workspace(tmp_path)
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
    message = str(info.value).lower()
    assert "region" in message or "statement" in message
    assert target.read_text(encoding="utf-8") == SRC


def test_region_still_applies_statement_blocks(tmp_path):
    _workspace(tmp_path)
    block = "```python\nreturn dict(item)\n```"
    text = apply_edit(tmp_path, "replace_region", "m.py", "get", "C", block,
                      selector="find:return item")
    assert "return dict(item)" in text
