import json

import pytest

from atomzero.agent_runtime import AgentSession
from atomzero.plan_audit import (
    audit_plan,
    format_audit,
    format_plan_runs,
    load_session_plan_runs,
    propose_audited_plan,
)
from atomzero.plan_audit import main as plan_main
from atomzero.tool_planner import execute_plan


def test_read_only_plan_is_allowed_and_low_risk():
    result = audit_plan([
        {"tool": "time"},
        {"tool": "calculator", "args": {"expression": "2 + 2"}},
    ])
    assert result["ok"] is True
    assert result["valid"] is True
    assert result["allowed"] is True
    assert result["risk"] == "low"
    assert result["requires_confirmation"] is False
    assert result["side_effects"] == []
    assert "ALLOWED" in format_audit(result)


def test_side_effect_plan_requires_confirmation():
    result = audit_plan([{"tool": "task_add", "args": {"text": "buy milk"}}])
    assert result["ok"] is True
    assert result["allowed"] is False
    assert result["requires_confirmation"] is True
    assert result["risk"] == "high"
    assert [item["tool"] for item in result["side_effects"]] == ["task_add"]
    codes = {issue["code"] for issue in result["issues"]}
    assert "confirmation_required" in codes
    assert "irreversible_unconfirmed" in codes


def test_confirmed_side_effect_plan_is_allowed_but_still_reported():
    result = audit_plan(
        [{"tool": "research", "args": {"query": "Ankara"}}], confirm=True)
    assert result["allowed"] is True
    assert result["requires_confirmation"] is False
    assert result["irreversible"]
    assert result["issues"] == []


@pytest.mark.parametrize("confirm", ["false", "true", 1])
def test_non_boolean_confirmation_does_not_allow_side_effects(confirm):
    result = audit_plan(
        [{"tool": "task_add", "args": {"text": "buy milk"}}], confirm=confirm)
    assert result["ok"] is True
    assert result["allowed"] is False
    assert result["confirm"] is False
    assert result["requires_confirmation"] is True
    codes = {issue["code"] for issue in result["issues"]}
    assert "confirmation_required" in codes


def test_non_boolean_confirmation_keeps_read_only_plan_allowed():
    result = audit_plan(
        [{"tool": "calculator", "args": {"expression": "2 + 2"}}],
        confirm="false")
    assert result["allowed"] is True
    assert result["confirm"] is False
    assert result["requires_confirmation"] is False
    assert result["issues"] == []


def test_propose_audited_plan_rejects_non_boolean_confirmation():
    def provider(prompt: str) -> str:
        return '{"steps": [{"tool": "task_add", "args": {"text": "buy milk"}}]}'

    result = propose_audited_plan(provider, "add a task", confirm="false")
    assert result["audit"]["allowed"] is False
    assert result["audit"]["confirm"] is False
    assert result["audit"]["requires_confirmation"] is True


def test_invalid_plan_is_blocked():
    result = audit_plan([{"tool": "shell", "args": {"cmd": "dir"}}])
    assert result["ok"] is False
    assert result["allowed"] is False
    assert result["risk"] == "blocked"
    assert result["issues"][0]["code"] == "invalid_plan"
    assert "BLOCKED" in format_audit(result)


def test_propose_audited_plan_never_allows_side_effect_without_confirm():
    def provider(prompt: str) -> str:
        return '{"steps": [{"tool": "task_add", "args": {"text": "buy milk"}}]}'

    result = propose_audited_plan(provider, "add a task")
    assert [step["tool"] for step in result["plan"]] == ["task_add"]
    assert result["audit"]["ok"] is True
    assert result["audit"]["allowed"] is False
    assert result["audit"]["requires_confirmation"] is True
    assert result["audit"]["risk"] == "high"


def test_propose_audited_plan_blocks_invalid_provider_output():
    def provider(prompt: str) -> str:
        return '{"steps": [{"tool": "shell", "args": {"cmd": "dir"}}]}'

    result = propose_audited_plan(provider, "run a command")
    assert result["plan"] == []
    assert result["audit"]["ok"] is False
    assert result["audit"]["risk"] == "blocked"
    assert result["audit"]["issues"][0]["code"] == "invalid_plan"


def test_propose_audited_plan_allows_read_only_plan():
    def provider(prompt: str) -> str:
        return '{"steps": [{"tool": "calculator", "args": {"expression": "2+2"}}]}'

    result = propose_audited_plan(provider, "what is 2+2?")
    assert result["plan"] == [
        {"tool": "calculator", "args": {"expression": "2+2"}}]
    assert result["audit"]["allowed"] is True
    assert result["audit"]["risk"] == "low"

def test_plan_run_history_is_bounded_and_cli_visible(tmp_path, capsys):
    path = tmp_path / "memory.json"
    session = AgentSession("history", path)
    execute_plan(session, [{"tool": "time"}])
    execute_plan(
        session, [{"tool": "task_add", "args": {"text": "secret milk"}}])
    execute_plan(
        session, [{"tool": "task_add", "args": {"text": "secret milk"}}],
        confirm=True)

    runs = session.plan_runs()
    assert [run["status"] for run in runs] == [
        "ok", "confirmation_required", "ok"]
    assert all("args" not in run and "results" not in run for run in runs)
    assert "secret milk" not in json.dumps(runs)
    assert session.plan_runs(1) == runs[-1:]
    assert len(session.plan_runs(99)) == 3

    loaded = load_session_plan_runs(path)
    assert loaded == runs
    text = format_plan_runs(loaded)
    assert "status=ok" in text
    assert "side_effects=task_add" in text
    assert "secret milk" not in text

    assert plan_main(["--session", str(path)]) == 0
    out = capsys.readouterr().out
    assert "Plan runs" in out
    assert "secret milk" not in out

    assert plan_main(["--session", str(path), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload == runs

    assert plan_main(["--session", str(path), "--limit", "1", "--json"]) == 0
    assert len(json.loads(capsys.readouterr().out)) == 1
    runs[0]["tools"].append("mutated")
    assert "mutated" not in session.human.data["plan_runs"][0]["tools"]


def test_plan_run_history_missing_file_is_a_clean_error(tmp_path, capsys):
    missing = tmp_path / "missing.json"
    assert plan_main(["--session", str(missing)]) == 2
    captured = capsys.readouterr()
    assert "atomzero-plan:" in captured.err
    assert "No plan runs recorded." not in captured.out


def test_malformed_run_entries_are_formatted_safely(tmp_path):
    import json

    from atomzero.plan_audit import format_plan_runs, main

    assert "tools=5" in format_plan_runs([{"tools": 5, "status": "ok"}])
    assert "tools=time" in format_plan_runs([{"tools": "time", "status": "ok"}])
    path = tmp_path / "memory.json"
    path.write_text(json.dumps({"plan_runs": [{"status": "ok", "tools": 5}]}),
                    encoding="utf-8")
    assert main(["--session", str(path)]) == 0


def test_a_falsy_non_list_plan_runs_is_rejected(tmp_path):
    import json

    import pytest

    from atomzero.plan_audit import load_session_plan_runs

    path = tmp_path / "memory.json"
    for bad in ({}, "", 0, False):
        path.write_text(json.dumps({"plan_runs": bad}), encoding="utf-8")
        with pytest.raises(ValueError):
            load_session_plan_runs(path)
    path.write_text(json.dumps({"plan_runs": None}), encoding="utf-8")
    assert load_session_plan_runs(path) == []


def test_the_limit_counts_only_valid_runs(tmp_path):
    import json

    from atomzero.plan_audit import load_session_plan_runs

    path = tmp_path / "memory.json"
    path.write_text(json.dumps({"plan_runs": [{"status": "ok"}, "corrupt"]}),
                    encoding="utf-8")
    assert load_session_plan_runs(path, 1) == [{"status": "ok"}]
