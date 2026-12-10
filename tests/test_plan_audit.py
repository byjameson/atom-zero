from atomzero.plan_audit import (
    audit_plan,
    format_audit,
    propose_audited_plan,
)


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
