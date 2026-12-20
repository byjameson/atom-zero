"""Regression test: pending line selectors rebase after line-changing edits."""
from research import cava_function_agent as agent


def test_pending_line_selectors_shift_after_line_changing_region_edit():
    edits = [
        {"action": "replace_region", "path": "m.py", "name": "a",
         "selector": "lines:10:10"},
        {"action": "replace_region", "path": "m.py", "name": "b",
         "selector": "lines:20:21"},
        {"action": "replace_region", "path": "m.py", "name": "c",
         "selector": "lines:30:30"},
        {"action": "replace_region", "path": "other.py", "name": "d",
         "selector": "lines:20:20"},
        {"action": "replace", "path": "m.py", "name": "e", "selector": ""},
    ]
    agent._shift_pending_line_selectors(edits, edits[0], "m.py", 10, 1)
    assert edits[0]["selector"] == "lines:10:10"
    assert edits[1]["selector"] == "lines:21:22"
    assert edits[2]["selector"] == "lines:31:31"
    assert edits[3]["selector"] == "lines:20:20"
    assert edits[4]["selector"] == ""


def test_pending_line_selectors_shift_back_when_region_shrinks():
    edits = [
        {"action": "replace_region", "path": "m.py", "name": "a",
         "selector": "lines:10:12"},
        {"action": "replace_region", "path": "m.py", "name": "b",
         "selector": "lines:20:20"},
    ]
    agent._shift_pending_line_selectors(edits, edits[0], "m.py", 12, -2)
    assert edits[1]["selector"] == "lines:18:18"
