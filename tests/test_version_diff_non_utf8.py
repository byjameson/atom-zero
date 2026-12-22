"""Hidden tests for version_diff.main non-UTF-8 input handling.

Defect: main catches only OSError around _read(), so a non-UTF-8 old/new file
raises UnicodeDecodeError out of the CLI instead of printing an input error
and returning exit code 2 like other unreadable inputs.
"""
from __future__ import annotations

import json

from atomzero.version_diff import main


def test_non_utf8_old_file_reports_input_error(tmp_path, capsys):
    bad = tmp_path / "old.txt"
    good = tmp_path / "new.txt"
    bad.write_bytes(b"\xff\xfe\x00bad bytes")
    good.write_text("A\n\nB", encoding="utf-8")
    code = main(["--old", str(bad), "--new", str(good)])
    captured = capsys.readouterr()
    assert code == 2
    assert "input error" in captured.err
    assert captured.out == ""


def test_non_utf8_new_file_reports_input_error(tmp_path, capsys):
    good = tmp_path / "old.txt"
    bad = tmp_path / "new.txt"
    good.write_text("A\n\nB", encoding="utf-8")
    bad.write_bytes(b"ok \xc3\x28 broken")
    code = main(["--old", str(good), "--new", str(bad)])
    captured = capsys.readouterr()
    assert code == 2
    assert "input error" in captured.err
    assert captured.out == ""


def test_non_utf8_input_with_json_flag_reports_input_error(tmp_path, capsys):
    bad = tmp_path / "bad.txt"
    good = tmp_path / "good.txt"
    bad.write_bytes(b"\x80\x81")
    good.write_text("A", encoding="utf-8")
    code = main(["--old", str(bad), "--new", str(good), "--json"])
    captured = capsys.readouterr()
    assert code == 2
    assert "input error" in captured.err
    assert captured.out == ""


def test_missing_file_still_reports_input_error(tmp_path, capsys):
    good = tmp_path / "good.txt"
    good.write_text("A", encoding="utf-8")
    code = main([
        "--old", str(tmp_path / "missing.txt"),
        "--new", str(good),
    ])
    captured = capsys.readouterr()
    assert code == 2
    assert "input error" in captured.err
    assert captured.out == ""


def test_control_valid_utf8_bom_files_json_diff(tmp_path, capsys):
    old = tmp_path / "old.txt"
    new = tmp_path / "new.txt"
    old.write_text("A\n\nB", encoding="utf-8-sig")
    new.write_text("A\n\nC", encoding="utf-8")
    code = main([
        "--old", str(old), "--new", str(new),
        "--old-label", "v1", "--new-label", "v2", "--json",
    ])
    captured = capsys.readouterr()
    assert code == 0
    payload = json.loads(captured.out)
    assert payload["old_label"] == "v1"
    assert payload["new_label"] == "v2"
    assert payload["summary"]["changed"] is True
    assert payload["summary"]["changed_blocks"] == 1
    assert payload["changes"]["changed"] == [{
        "old": "B", "new": "C"}]


def test_control_text_output_and_identical_documents(tmp_path, capsys):
    old = tmp_path / "old.txt"
    new = tmp_path / "new.txt"
    old.write_text("Same paragraph.", encoding="utf-8")
    new.write_text("Same paragraph.", encoding="utf-8")
    code = main(["--old", str(old), "--new", str(new)])
    captured = capsys.readouterr()
    assert code == 0
    assert "Document diff: old -> new" in captured.out
    assert "similarity 1.000" in captured.out
