"""Hidden audit62 tests 3/4: freshness.main oversized-int JSON ValueError.

Target: atomzero/freshness.py::main(). The JSON input read is parsed inside
except (OSError, UnicodeError, json.JSONDecodeError). A JSON integer literal
over Python's digit limit makes json.loads raise a plain ValueError (not
JSONDecodeError); it escapes raw as a traceback instead of printing
`input error: ...` and returning 2. Oversized-int JSON files/stdin must return
the normal input-error code 2; valid/malformed inputs and report output stay
unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import io
import json

import pytest

from atomzero import freshness


HUGE = "9" * 5000


def _file(tmp_path, text, name="hits.json"):
    path = tmp_path / name
    if isinstance(text, bytes):
        path.write_bytes(text)
    else:
        path.write_text(text, encoding="utf-8")
    return path


def _run(argv, capsys):
    try:
        code = freshness.main(argv)
        captured = capsys.readouterr()
        return code, captured.out, captured.err
    finally:
        capsys.readouterr()


# ---------------------------------------------------------------- defects

def test_defect_file_huge_positive_int_returns_2(tmp_path, capsys):
    path = _file(tmp_path, '[{"source": "s", "chunk": "2025-01-01", "n": '
                        + HUGE + "}]")
    code, out, err = _run(["--file", str(path)], capsys)
    assert code == 2
    assert out == ""
    assert err.startswith("input error:")


def test_defect_file_huge_negative_int_in_hits_object_returns_2(tmp_path,
                                                               capsys):
    path = _file(tmp_path, '{"hits": [{"chunk": "2025-01-01", "n": -'
                        + HUGE + "}]}")
    code, out, err = _run(["--file", str(path)], capsys)
    assert code == 2
    assert out == ""
    assert err.startswith("input error:")


def test_defect_file_huge_int_in_extra_field_returns_2(tmp_path, capsys):
    path = _file(tmp_path, '{"hits": [{"source": "s", "chunk": '
                        '"2025-01-01"}], "extra": ' + HUGE + "}")
    code, out, err = _run(["--file", str(path), "--json"], capsys)
    assert code == 2
    assert out == ""
    assert err.startswith("input error:")


def test_defect_stdin_huge_int_returns_2(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin",
                        io.StringIO('[{"chunk": "2025-01-01", "n": '
                                    + HUGE + "}]"))
    code, out, err = _run([], capsys)
    assert code == 2
    assert out == ""
    assert err.startswith("input error:")


def test_defect_huge_int_with_now_option_returns_2(tmp_path, capsys):
    path = _file(tmp_path, '[{"source": "s", "chunk": "2025-01-01", "n": '
                        + HUGE + "}]")
    code, out, err = _run(["--file", str(path), "--now", "2026-01-01"],
                          capsys)
    assert code == 2
    assert out == ""
    assert err.startswith("input error:")


# ---------------------------------------------------------------- controls

def test_control_valid_hits_file_json_report(tmp_path, capsys):
    path = _file(tmp_path, json.dumps([
        {"source": "note.md", "chunk": "Updated 2025-12-01."}]))
    code, out, err = _run(
        ["--file", str(path), "--now", "2026-01-01", "--json"], capsys)
    assert code == 0
    assert err == ""
    report = json.loads(out)
    assert report["summary"]["hit_count"] == 1
    assert report["hits"][0]["status"] == "fresh"
    assert report["hits"][0]["date"] == "2025-12-01"


def test_control_valid_hits_object_file(tmp_path, capsys):
    path = _file(tmp_path, json.dumps({"hits": [
        {"source": "note.md", "chunk": "Updated 2025-12-01."}]}))
    code, out, err = _run(
        ["--file", str(path), "--now", "2026-01-01"], capsys)
    assert code == 0
    assert err == ""
    assert "2025-12-01" in out


def test_control_invalid_json_syntax_returns_2(tmp_path, capsys):
    path = _file(tmp_path, "{not json")
    code, out, err = _run(["--file", str(path)], capsys)
    assert code == 2
    assert out == ""
    assert err.startswith("input error:")


def test_control_invalid_utf8_returns_2(tmp_path, capsys):
    path = _file(tmp_path, b'[{"source": "s", "chunk": "\xff"}]')
    code, out, err = _run(["--file", str(path)], capsys)
    assert code == 2
    assert out == ""
    assert err.startswith("input error:")


def test_control_non_list_and_empty_inputs_unchanged(capsys):
    monkeypatch = pytest.MonkeyPatch()
    try:
        monkeypatch.setattr("sys.stdin", io.StringIO('"scalar"'))
        code, out, err = _run([], capsys)
        assert code == 2
        assert out == ""
        assert "hits must be a JSON list" in err
        monkeypatch.setattr("sys.stdin", io.StringIO("[]"))
        code, out, err = _run([], capsys)
        assert code == 2
        assert out == ""
        assert "no hits" in err
    finally:
        monkeypatch.undo()


def test_control_missing_file_returns_2(tmp_path, capsys):
    code, out, err = _run(
        ["--file", str(tmp_path / "missing.json")], capsys)
    assert code == 2
    assert out == ""
    assert err.startswith("input error:")
