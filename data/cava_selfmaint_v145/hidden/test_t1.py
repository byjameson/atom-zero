import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.consensus import main


def test_file_non_utf8_is_an_input_error(tmp_path, capsys):
    path = tmp_path / "hits.json"
    path.write_text("[]", encoding="utf-16")
    assert main(["--file", str(path)]) == 2
    captured = capsys.readouterr()
    assert "input error" in captured.err
    assert "Traceback" not in captured.err


def test_file_utf8_still_reports_no_hits(tmp_path, capsys):
    path = tmp_path / "hits.json"
    path.write_text("[]", encoding="utf-8")
    assert main(["--file", str(path)]) == 2
    captured = capsys.readouterr()
    assert "no hits" in captured.err
