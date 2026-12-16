import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.accepted_tools import AcceptedToolError, load_tools


def test_list_payload_is_rejected_with_a_tool_error(tmp_path):
    path = tmp_path / "tools.json"
    path.write_text("[]", encoding="utf-8")
    with pytest.raises(AcceptedToolError):
        load_tools(path)


def test_empty_tool_object_loads(tmp_path):
    path = tmp_path / "tools.json"
    path.write_text('{"tools": []}', encoding="utf-8")
    assert load_tools(path) == {}
