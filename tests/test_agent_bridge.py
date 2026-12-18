import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from atomzero.agent_bridge import build_task_packet, render_markdown

ROOT = Path(__file__).resolve().parents[1]
ACTION = {
    "action_id": "imp-01-conflicts",
    "kind": "conflicts",
    "title": "Claim conflicts",
    "detail": "Resolve conflicting claims.",
    "acceptance": "resolve conflicting claims and rerun claim audit",
    "requires_human": True,
}


def run_cli(*args: str):
    return subprocess.run(
        [sys.executable, "-m", "atomzero.agent_bridge", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={"PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8"},
        check=False,
    )


def test_packet_is_data_only_and_human_gated():
    packet = build_task_packet(
        ACTION,
        allowed_files=["src/atomzero/claims.py", "tests/test_claims.py"],
        checks=["pytest:tests/test_claims.py"],
        repository="C:/work/atom-zero",
    )
    assert packet["requires_human"] is True
    assert packet["auto_start"] is False
    assert packet["handoff"] == "external_agent_harness_only"
    assert packet["weights_changed"] is False
    assert packet["allowed_files"] == [
        "src/atomzero/claims.py", "tests/test_claims.py"]
    assert packet["checks"] == ["pytest:tests/test_claims.py"]
    assert packet["acceptance"]


def test_packet_rejects_unsafe_inputs():
    try:
        build_task_packet({**ACTION, "requires_human": False},
                          allowed_files=["a.py"], checks=["pytest:a.py"])
    except ValueError:
        pass
    else:
        raise AssertionError("human gate must be required")
    try:
        build_task_packet(ACTION, allowed_files=[], checks=["pytest:a.py"])
    except ValueError:
        pass
    else:
        raise AssertionError("allowed_files must not be empty")
    try:
        build_task_packet(ACTION, allowed_files=["a.py"], checks=["shell:dir"])
    except ValueError:
        pass
    else:
        raise AssertionError("shell check must be rejected")


def test_packet_rejects_unsafe_paths_and_checks():
    for bad in ("", ".", "/abs.py", "C:/x.py", "../x.py", "~/x.py",
                "src//x.py"):
        with pytest.raises(ValueError):
            build_task_packet(
                ACTION, allowed_files=[bad], checks=["pytest:a.py"])
    for bad in ("pytest:", "pytest:/abs.py", "pytest:../x.py",
                "aisc:C:/x.toml", "pytest:~/x.py", "shell:x", "manual:"):
        with pytest.raises(ValueError):
            build_task_packet(
                ACTION, allowed_files=["a.py"], checks=[bad])


def test_packet_custom_constraints_and_markdown():
    packet = build_task_packet(
        ACTION, allowed_files=["a.py"], checks=["manual:review"],
        constraints=["do not touch data"])
    assert packet["constraints"] == ["do not touch data"]
    text = render_markdown(packet)
    assert "# Agent task packet" in text
    assert "src/atomzero" not in text
    assert "external harness" in text


def test_cli_json_and_action_selection(tmp_path):
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"actions": [ACTION]}), encoding="utf-8")
    result = run_cli(
        "--plan", str(plan), "--action-id", ACTION["action_id"],
        "--allowed-file", "src/atomzero/claims.py",
        "--check", "pytest:tests/test_claims.py", "--json")
    assert result.returncode == 0, result.stderr
    packet = json.loads(result.stdout)
    assert packet["action_id"] == ACTION["action_id"]
    assert packet["checks"] == ["pytest:tests/test_claims.py"]


def test_cli_markdown(tmp_path):
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"actions": [ACTION]}), encoding="utf-8")
    result = run_cli(
        "--plan", str(plan), "--allowed-file", "a.py",
        "--check", "manual:review")
    assert result.returncode == 0, result.stderr
    assert "# Agent task packet" in result.stdout


def test_cli_invalid_exit_two(tmp_path):
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"actions": []}), encoding="utf-8")
    result = run_cli("--plan", str(plan), "--allowed-file", "a.py",
                     "--check", "manual:review")
    assert result.returncode == 2
    assert "input error" in result.stderr


def test_paths_reject_embedded_newlines():
    import pytest

    from atomzero.agent_bridge import build_task_packet

    action = {"action_id": "imp-01", "kind": "k", "acceptance": "done",
              "requires_human": True}
    with pytest.raises(ValueError):
        build_task_packet(action, allowed_files=["a.py\n## x"],
                          checks=["manual:ok"])
    with pytest.raises(ValueError):
        build_task_packet(action, allowed_files=["a.py"],
                          checks=["manual:ok\nrm -rf ."])


def test_action_id_selection_normalizes_whitespace(monkeypatch):
    import io
    import json

    from atomzero.agent_bridge import main

    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps({"actions": [
        {"action_id": " imp-01 ", "kind": "k", "acceptance": "done",
         "requires_human": True}]})))
    assert main(["--plan", "-", "--action-id", "imp-01",
                 "--allowed-file", "a.py", "--check", "manual:ok",
                 "--json"]) == 0


def test_non_utf8_stdout_writes_utf8_bytes(tmp_path, monkeypatch):
    import io
    import sys

    from atomzero.agent_bridge import main

    class Cp1254:
        encoding = "cp1254"

        def __init__(self):
            self.buffer = io.BytesIO()

        def write(self, value):
            value.encode("cp1254")

        def flush(self):
            pass

    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"actions": [
        {"action_id": "x", "kind": "k", "title": "caf\u00e9 \U0001F600",
         "acceptance": "y", "requires_human": True}]}), encoding="utf-8")
    fake = Cp1254()
    monkeypatch.setattr(sys, "stdout", fake)
    assert main(["--plan", str(plan), "--allowed-file", "a.py",
                 "--check", "manual:review", "--json"]) == 0
    assert "\U0001F600".encode("utf-8") in fake.buffer.getvalue()
