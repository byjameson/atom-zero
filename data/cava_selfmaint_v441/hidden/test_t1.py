"""Hidden audit70 tests: defect_scan.scan_paths UTF-8 BOM handling.

Target: atomzero/defect_scan.py::scan_paths(). It reads Python files with
encoding="utf-8" instead of "utf-8-sig"; a valid UTF-8 BOM left by CPython-
accepted files becomes U+FEFF at the start and ast.parse raises SyntaxError,
so the file is skipped instead of scanned for findings. BOM files must scan
normally; non-BOM syntax errors and regular findings stay unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import json

from atomzero.defect_scan import main, scan_paths

DUP = 'X = {"a": 1, "a": 2}\n'
CLEAN = "X = 1\n"
BAD = "def broken(:\n"
OVERREAD = (
    'import re\n'
    'def _arithmetic(low):\n'
    '    for pattern in (r"\\b(\\d+)\\s+parts?\\s+each\\b",):\n'
    '        match = re.search(pattern, low)\n'
    '        if match:\n'
    '            first, second = int(match.group(1)), int(match.group(2))\n'
    '            return first * second\n'
)


def _write_bom(path, text):
    path.write_bytes(b"\xef\xbb\xbf" + text.encode("utf-8"))
    return path


# ---------------------------------------------------------------- defects

def test_defect_bom_duplicate_key_file_is_scanned(tmp_path):
    path = _write_bom(tmp_path / "bom_dup.py", DUP)
    report = scan_paths(tmp_path)
    assert report["scanned"] == 1
    assert report["skipped"] == []
    assert len(report["findings"]) == 1
    finding = report["findings"][0]
    assert finding["kind"] == "duplicate_dict_key"
    assert finding["path"] == str(path)


def test_defect_bom_regex_overread_file_is_scanned(tmp_path):
    _write_bom(tmp_path / "bom_regex.py", OVERREAD)
    report = scan_paths(tmp_path)
    assert report["scanned"] == 1
    assert report["skipped"] == []
    kinds = [finding["kind"] for finding in report["findings"]]
    assert "regex_group_overread" in kinds


def test_defect_bom_clean_file_is_not_skipped(tmp_path):
    _write_bom(tmp_path / "bom_clean.py", CLEAN)
    report = scan_paths(tmp_path)
    assert report["scanned"] == 1
    assert report["findings"] == []
    assert report["skipped"] == []


def test_defect_single_bom_file_root_is_scanned(tmp_path):
    path = _write_bom(tmp_path / "only.py", DUP)
    report = scan_paths(path)
    assert report["scanned"] == 1
    assert report["skipped"] == []
    assert len(report["findings"]) == 1
    assert report["findings"][0]["kind"] == "duplicate_dict_key"


def test_defect_bom_only_empty_file_is_not_skipped(tmp_path):
    path = tmp_path / "empty_bom.py"
    path.write_bytes(b"\xef\xbb\xbf")
    report = scan_paths(path)
    assert report["scanned"] == 1
    assert report["findings"] == []
    assert report["skipped"] == []


def test_defect_bom_non_ascii_clean_file_is_scanned(tmp_path):
    _write_bom(tmp_path / "unicode.py", 'X = "caf\u00e9"\n')
    report = scan_paths(tmp_path)
    assert report["scanned"] == 1
    assert report["findings"] == []
    assert report["skipped"] == []


# ---------------------------------------------------------------- controls

def test_control_non_bom_syntax_error_still_skipped(tmp_path):
    (tmp_path / "bad.py").write_text(BAD, encoding="utf-8")
    report = scan_paths(tmp_path)
    assert report["scanned"] == 1
    assert report["findings"] == []
    assert len(report["skipped"]) == 1


def test_control_non_bom_duplicate_key_still_reported(tmp_path):
    (tmp_path / "dup.py").write_text(DUP, encoding="utf-8")
    report = scan_paths(tmp_path)
    assert len(report["findings"]) == 1
    assert report["findings"][0]["kind"] == "duplicate_dict_key"
    assert report["skipped"] == []


def test_control_non_bom_clean_file_clean(tmp_path):
    (tmp_path / "clean.py").write_text(CLEAN, encoding="utf-8")
    report = scan_paths(tmp_path)
    assert report["scanned"] == 1
    assert report["findings"] == []
    assert report["skipped"] == []


def test_control_mixed_directory_counts(tmp_path):
    _write_bom(tmp_path / "bom_dup.py", DUP)
    (tmp_path / "plain_dup.py").write_text(DUP, encoding="utf-8")
    (tmp_path / "bad.py").write_text(BAD, encoding="utf-8")
    report = scan_paths(tmp_path)
    assert report["scanned"] == 3
    assert len(report["findings"]) == 2
    assert len(report["skipped"]) == 1


def test_control_cli_reports_bom_duplicate_and_returns_one(tmp_path, capsys):
    path = _write_bom(tmp_path / "bom_dup.py", DUP)
    code = main([str(path)])
    payload = json.loads(capsys.readouterr().out)
    assert code == 1
    assert len(payload["findings"]) == 1
    assert payload["findings"][0]["kind"] == "duplicate_dict_key"
    assert payload["skipped"] == []
