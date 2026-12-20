"""Hidden tests for defect_scan.duplicate_dict_keys literal key forms."""
from __future__ import annotations

from pathlib import Path

import pytest

from atomzero.defect_scan import duplicate_dict_keys, scan_paths


@pytest.mark.parametrize("source,key", [
    ('X = {+1: "a", 1: "b"}\n', 1),
    ('X = {1: "a", +1: "b"}\n', 1),
    ('X = {+1.5: "a", 1.5: "b"}\n', 1.5),
    ('X = {(1, 2): "a", (1, 2): "b"}\n', (1, 2)),
    ('X = {(1, -2): "a", (1, -2): "b"}\n', (1, -2)),
    ('X = {((1, 2), 3): "a", ((1, 2), 3): "b"}\n', ((1, 2), 3)),
])
def test_duplicate_literal_keys_are_reported(source, key):
    findings = duplicate_dict_keys(source)
    assert findings == [{
        "kind": "duplicate_dict_key", "line": 1, "key": key}]


def test_control_existing_negative_and_none_keys_still_reported():
    assert duplicate_dict_keys("X = {-1: 'a', -1: 'b'}\n")[0]["key"] == -1
    assert duplicate_dict_keys("X = {None: 1, None: 2}\n")[0]["key"] is None


def test_control_unique_and_computed_keys_stay_clean():
    source = (
        'key = "a"\n'
        'X = {key: 1, +1: 2, 2: 3, (1, 2): 4, (1, 3): 5, None: 6}\n'
    )
    assert duplicate_dict_keys(source) == []
    assert duplicate_dict_keys("X = {1 + 1: 'a', 2: 'b'}\n") == []
    assert duplicate_dict_keys("X = {[1]: 'a', [1]: 'b'}\n") == []


def test_control_scan_source_and_paths_tag_duplicate(tmp_path):
    path = tmp_path / "sample.py"
    path.write_text('X = {+1: "a", 1: "b"}\n', encoding="utf-8")
    report = scan_paths(path)
    assert len(report["findings"]) == 1
    finding = report["findings"][0]
    assert finding["check"] == "duplicate_dict_keys"
    assert finding["key"] == 1
