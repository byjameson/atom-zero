import io
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.agent_bridge import main


class _Cp1254:
    """Minimal stdout that behaves like a Windows cp1254 console."""

    encoding = "cp1254"

    def __init__(self):
        self.buffer = io.BytesIO()
        self.text = ""

    def write(self, value):
        value.encode("cp1254")
        self.text += value

    def flush(self):
        pass


def _plan(tmp_path):
    path = tmp_path / "plan.json"
    path.write_text(json.dumps({"actions": [
        {"action_id": "x", "kind": "k", "title": "caf\u00e9 \U0001F600",
         "acceptance": "y", "requires_human": True}]}), encoding="utf-8")
    return path


def test_non_utf8_stdout_does_not_crash(tmp_path, monkeypatch):
    fake = _Cp1254()
    monkeypatch.setattr(sys, "stdout", fake)
    code = main(["--plan", str(_plan(tmp_path)), "--allowed-file", "a.py",
                 "--check", "manual:review", "--json"])
    assert code == 0
    assert "\U0001F600".encode("utf-8") in fake.buffer.getvalue()


def test_utf8_stdout_still_prints(tmp_path, capsys):
    code = main(["--plan", str(_plan(tmp_path)), "--allowed-file", "a.py",
                 "--check", "manual:review", "--json"])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["action_id"] == "x"
