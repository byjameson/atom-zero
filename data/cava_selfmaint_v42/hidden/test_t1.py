import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from research.cava_function_agent import apply_edit, extract_region_block

SRC = '''class C:
    def get(self, name):
        for item in self.items:
            if item["name"] == name:
                return item
        return None
'''


def test_region_block_strips_selector_echo():
    raw = "```python\nfind:x = 1\nreturn item\n```"
    assert extract_region_block(raw) == "return item"


def test_region_block_with_only_echo_raises():
    raw = "```python\nfind:x = 1\n```"
    with pytest.raises(ValueError) as info:
        extract_region_block(raw)
    assert "empty" in str(info.value).lower()


def test_apply_edit_strips_echo_before_writing(tmp_path):
    (tmp_path / "m.py").write_text(SRC, encoding="utf-8")
    block = "```python\nfind:item = 1\nreturn dict(item)\n```"
    text = apply_edit(tmp_path, "replace_region", "m.py", "get", "C", block,
                      selector="find:return item")
    assert "find:item" not in text
    assert "return dict(item)" in text
