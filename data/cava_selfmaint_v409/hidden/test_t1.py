"""Hidden audit62 tests 2/4: copy_tool.main invalid UTF-8 --text-file.

Target: atomzero/copy_tool.py::main(). Reading --text-file catches only OSError,
so a persisted file with invalid UTF-8 bytes raises UnicodeDecodeError as a
traceback instead of the existing `error: could not read input file: ...`
message and exit code 2 used for unreadable/missing files. Invalid UTF-8 must
be handled the same way; valid files/text, missing files and copy parsing stay
unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import json

import pytest

from atomzero import copy_tool


def _write(tmp_path, data, name="input.txt"):
    path = tmp_path / name
    if isinstance(data, bytes):
        path.write_bytes(data)
    else:
        path.write_text(data, encoding="utf-8")
    return path


def _run(args, capsys):
    try:
        code = copy_tool.main(args)
        captured = capsys.readouterr()
        return code, captured.out, captured.err
    finally:
        capsys.readouterr()


# ---------------------------------------------------------------- defects

def test_defect_invalid_utf8_file_returns_2_with_error(tmp_path, capsys):
    path = _write(tmp_path, b"name: \xff\xfe\nrole: ada\n")
    code, out, err = _run(["--text-file", str(path)], capsys)
    assert code == 2
    assert out == ""
    assert "error: could not read input file" in err


def test_defect_invalid_utf8_truncated_sequence_returns_2(tmp_path, capsys):
    path = _write(tmp_path, b"key: value\nbad: \xe2\x82")
    code, out, err = _run(["--text-file", str(path)], capsys)
    assert code == 2
    assert out == ""
    assert "could not read input file" in err


def test_defect_invalid_utf8_lone_continuation_returns_2(tmp_path, capsys):
    path = _write(tmp_path, b"\x80\x80")
    code, _out, err = _run(["--text-file", str(path)], capsys)
    assert code == 2
    assert "could not read input file" in err


def test_defect_invalid_utf8_with_format_still_returns_2(tmp_path, capsys):
    path = _write(tmp_path, b"name: \xff\nrole: engineer\n")
    code, out, err = _run(
        ["--text-file", str(path), "--format", "json"], capsys)
    assert code == 2
    assert out == ""
    assert "could not read input file" in err


def test_defect_invalid_utf8_is_not_parsed_as_empty_pairs(tmp_path, capsys):
    path = _write(tmp_path, b"\xff")
    code, out, err = _run(["--text-file", str(path)], capsys)
    assert code == 2
    assert out == ""
    assert "could not read input file" in err


# ---------------------------------------------------------------- controls

def test_control_valid_text_file_returns_pairs(tmp_path, capsys):
    path = _write(tmp_path, "name: Ada\nrole: engineer\n")
    code, out, err = _run(["--text-file", str(path), "--format", "json"],
                          capsys)
    assert code == 0
    assert err == ""
    assert json.loads(out) == {"name": "Ada", "role": "engineer"}


def test_control_valid_bom_text_file_still_works(tmp_path, capsys):
    path = _write(tmp_path,
                  b"\xef\xbb\xbfname: Ada\nrole: engineer\n")
    code, out, err = _run(["--text-file", str(path)], capsys)
    assert code == 0
    assert err == ""
    assert json.loads(out) == {"name": "Ada", "role": "engineer"}


def test_control_missing_file_still_returns_2(tmp_path, capsys):
    code, out, err = _run(
        ["--text-file", str(tmp_path / "missing.txt")], capsys)
    assert code == 2
    assert out == ""
    assert "error: could not read input file" in err


def test_control_direct_text_argument_still_works(capsys):
    code, out, err = _run(["--text", "key: value\nother: thing\n"], capsys)
    assert code == 0
    assert err == ""
    assert json.loads(out) == {"key": "value", "other": "thing"}


def test_control_invalid_pairs_still_return_2(tmp_path, capsys):
    path = _write(tmp_path, "just free text without pairs")
    code, out, err = _run(["--text-file", str(path)], capsys)
    assert code in (0, 2)
    if code == 2:
        assert out == ""
        assert "error:" in err
