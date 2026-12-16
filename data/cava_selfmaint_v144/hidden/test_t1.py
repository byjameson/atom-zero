import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.claims import main


def test_file_non_utf8_is_an_input_error(tmp_path, capsys):
    path = tmp_path / "note.txt"
    path.write_text("hello", encoding="utf-16")
    assert main(["--file", str(path)]) == 2
    captured = capsys.readouterr()
    assert "cannot read file" in captured.err
    assert "Traceback" not in captured.err


def test_file_utf8_still_audits(tmp_path, capsys):
    path = tmp_path / "note.txt"
    path.write_text("The battery lasts 8 hours.", encoding="utf-8")
    assert main(["--file", str(path)]) == 0
    captured = capsys.readouterr()
    assert "Query:" in captured.out
