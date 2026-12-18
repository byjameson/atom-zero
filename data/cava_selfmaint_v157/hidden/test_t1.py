import io
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.teacher_verification import main

PAYLOAD = ('{"answer": "The Skyline battery lasts 8 hours.", '
           '"hits": [{"source": "a.md", '
           '"chunk": "The Skyline battery lasts 8 hours."}]}')


def test_stdin_with_a_bom_is_accepted(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", io.StringIO("\ufeff" + PAYLOAD))
    assert main(["--answer-json", "-", "--json"]) == 0
    assert "verified" in capsys.readouterr().out


def test_stdin_without_a_bom_still_works(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", io.StringIO(PAYLOAD))
    assert main(["--answer-json", "-", "--json"]) == 0
    assert "verified" in capsys.readouterr().out
