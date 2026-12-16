import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.plan_audit import main as plan_main


def test_invalid_steps_json_is_a_clean_error(capsys):
    assert plan_main(["--steps", "{not-json"]) == 2
    captured = capsys.readouterr()
    assert "atomzero-plan:" in captured.err
    assert "Traceback" not in captured.err
    assert captured.out == ""


def test_missing_plan_file_is_a_clean_error(tmp_path, capsys):
    missing = tmp_path / "missing-plan.json"
    assert plan_main(["--file", str(missing)]) == 2
    captured = capsys.readouterr()
    assert "atomzero-plan:" in captured.err
    assert "Traceback" not in captured.err
    assert captured.out == ""


def test_invalid_plan_file_json_is_a_clean_error(tmp_path, capsys):
    bad = tmp_path / "bad-plan.json"
    bad.write_text("{not-json", encoding="utf-8")
    assert plan_main(["--file", str(bad)]) == 2
    captured = capsys.readouterr()
    assert "atomzero-plan:" in captured.err
    assert "Traceback" not in captured.err
    assert captured.out == ""


def test_valid_file_and_steps_inputs_still_audit(tmp_path, capsys):
    plan = [{"tool": "time"}]
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(plan), encoding="utf-8")

    assert plan_main(["--file", str(path), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["allowed"] is True

    assert plan_main(["--steps", json.dumps(plan), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["allowed"] is True
