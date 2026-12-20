"""Tests for the deterministic defect scanner."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.defect_scan import (  # noqa: E402
    duplicate_dict_keys, regex_group_overreads, scan_paths, scan_source)


DUP_SOURCE = '''
def audit():
    changed = True
    return {
        "summary": {
            "changed": len([1, 2]),
            "unchanged": 0,
            "changed": changed,
        },
    }
'''


def test_duplicate_dict_key_is_reported():
    findings = duplicate_dict_keys(DUP_SOURCE)
    assert len(findings) == 1
    assert findings[0]["kind"] == "duplicate_dict_key"
    assert findings[0]["key"] == "changed"


def test_unique_keys_produce_no_finding():
    source = 'X = {"a": 1, "b": 2}\n'
    assert duplicate_dict_keys(source) == []


def test_computed_keys_are_ignored():
    source = 'key = "a"\nX = {key: 1, "b": 2}\n'
    assert duplicate_dict_keys(source) == []


OVERREAD_SOURCE = r'''
def _arithmetic(low):
    for pattern in (
        r"\b(\d+)\s+parts?\s+each\b",
        r"\b(\d+)\s+trays?\s+hold\s+(\d+)\s+parts?\b",
    ):
        match = re.search(pattern, low)
        if match:
            first, second = int(match.group(1)), int(match.group(2))
            return first * second
'''


def test_regex_group_overread_is_reported():
    findings = regex_group_overreads(OVERREAD_SOURCE)
    assert len(findings) == 1
    assert findings[0]["kind"] == "regex_group_overread"
    assert findings[0]["groups"] == 1
    assert findings[0]["reads"] == 2
    assert "parts?\\s+each" in findings[0]["pattern"]


def test_two_group_patterns_are_clean():
    source = r'''
def f(low):
    for pattern in (r"(\d+)\s+and\s+(\d+)",):
        match = re.search(pattern, low)
        if match:
            return int(match.group(1)) * int(match.group(2))
'''
    assert regex_group_overreads(source) == []


def test_loop_without_group_reads_is_clean():
    source = r'''
def f(low):
    for pattern in (r"(\d+)",):
        match = re.search(pattern, low)
        if match:
            return int(match.group(1))
'''
    assert regex_group_overreads(source) == []


def test_group_one_read_on_a_zero_group_pattern_is_reported():
    source = r'''
import re


def f(text):
    for pattern in (r"todo", r"(\d+)"):
        match = re.search(pattern, text)
        if match:
            return match.group(1)
'''
    findings = regex_group_overreads(source)
    assert len(findings) == 1
    assert findings[0]["kind"] == "regex_group_overread"
    assert findings[0]["pattern"] == "todo"
    assert findings[0]["groups"] == 0
    assert findings[0]["reads"] == 1


def test_group_zero_read_on_a_zero_group_pattern_is_clean():
    source = r'''
import re


def f(text):
    for pattern in (r"todo",):
        match = re.search(pattern, text)
        if match:
            return match.group(0)
'''
    assert regex_group_overreads(source) == []


def test_broken_pattern_is_reported_as_compile_error():
    source = r'''
def f(low):
    for pattern in (r"(\d+", r"(\d+)\s+(\d+)"):
        match = re.search(pattern, low)
        if match:
            return int(match.group(1)) * int(match.group(2))
'''
    findings = regex_group_overreads(source)
    kinds = [item["kind"] for item in findings]
    assert kinds == ["regex_compile_error"]


def test_scan_source_tags_path_and_check():
    findings = scan_source(DUP_SOURCE, "pkg/mod.py")
    assert findings[0]["path"] == "pkg/mod.py"
    assert findings[0]["check"] == "duplicate_dict_keys"
    assert isinstance(findings[0]["line"], int)


def test_scan_paths_skips_unparsable_files(tmp_path):
    good = tmp_path / "good.py"
    good.write_text("X = {'a': 1, 'a': 2}\n", encoding="utf-8")
    bad = tmp_path / "bad.py"
    bad.write_text("def broken(:\n", encoding="utf-8")
    report = scan_paths(tmp_path)
    assert report["scanned"] == 2
    assert len(report["findings"]) == 1
    assert report["findings"][0]["path"].endswith("good.py")
    assert len(report["skipped"]) == 1
    assert report["skipped"][0]["path"].endswith("bad.py")


def test_cli_prints_json_and_returns_zero_for_clean_tree(tmp_path):
    clean = tmp_path / "clean.py"
    clean.write_text("X = {'a': 1}\n", encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, "-m", "atomzero.defect_scan", str(clean)],
        capture_output=True, text=True, encoding="utf-8",
        cwd=str(REPO / "src"))
    assert proc.returncode == 0
    report = json.loads(proc.stdout)
    assert report["findings"] == []


@pytest.mark.parametrize("path", ["src/atomzero"])
def test_current_tree_has_no_duplicate_keys(path):
    report = scan_paths(REPO / path)
    kinds = [item["kind"] for item in report["findings"]]
    assert "duplicate_dict_key" not in kinds


def test_negative_constant_key_duplicate_is_reported():
    findings = duplicate_dict_keys("X = {-1: 'a', -1: 'b'}\n")
    assert len(findings) == 1
    assert findings[0]["kind"] == "duplicate_dict_key"
    assert findings[0]["key"] == -1


def test_none_key_duplicate_is_reported():
    findings = duplicate_dict_keys("X = {None: 1, None: 2}\n")
    assert len(findings) == 1
    assert findings[0]["kind"] == "duplicate_dict_key"
    assert findings[0]["key"] is None


def test_computed_and_unique_keys_stay_clean():
    source = 'key = "a"\nX = {key: 1, -1: 2, None: 3}\n'
    assert duplicate_dict_keys(source) == []


"""Hidden tests for defect_scan.duplicate_dict_keys literal key forms."""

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
