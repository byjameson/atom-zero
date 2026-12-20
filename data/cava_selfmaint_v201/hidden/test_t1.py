"""Hidden tests for execute_skill empty-message provider failure reporting."""
from __future__ import annotations

import json

import pytest

from atomzero.skills import (
    SkillRegistry, _emit, execute_chain, execute_skill)

SKILL = {
    "name": "provider",
    "prompt": "P: {query}",
    "use_context": False,
    "provider": True,
}


class SilentProviderError(Exception):
    pass


@pytest.mark.parametrize("exc", [
    RuntimeError(), ValueError(), TimeoutError(), SilentProviderError(),
])
def test_empty_message_provider_exception_sets_truthy_provider_error(exc):
    def generator(prompt):
        raise exc

    result = execute_skill(SKILL, "hello", generator=generator)
    assert result["provider_called"] is False
    assert result["provider_error"]
    assert isinstance(result["provider_error"], str)
    assert "failed" in result["reply"].lower()
    assert result["tool_calls"] == [{"name": "skill", "skill": "provider"}]


def test_empty_message_provider_failure_fails_emit_and_chain(capsys):
    def generator(prompt):
        raise SilentProviderError()

    result = execute_skill(SKILL, "hello", generator=generator)
    assert _emit(result) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is False
    assert payload["error"]
    assert payload["provider_error"]

    registry = SkillRegistry([dict(SKILL)])
    chained = execute_chain(
        registry, ["provider"], "hello", generator=generator)
    assert chained["provider_calls"] == 0
    assert chained["provider_error"]
    assert chained["steps"][0]["provider_error"]


def test_empty_message_provider_failure_exits_nonzero_from_cli(
        tmp_path, monkeypatch, capsys):
    from atomzero.skills import main
    from atomzero import teacher_provider

    class FakeProvider:
        def __init__(self, *args, **kwargs):
            pass

        def ask(self, prompt, max_tokens=512):
            raise SilentProviderError()

    monkeypatch.setattr(teacher_provider, "TeacherProvider", FakeProvider)
    directory = tmp_path / "skills"
    directory.mkdir()
    (directory / "p.json").write_text(json.dumps({
        "name": "provider",
        "triggers": ["hello"],
        "prompt": "P: {query}",
        "provider": True,
    }), encoding="utf-8")
    code = main([
        "--dir", str(directory), "run", "provider", "hello",
        "--provider-url", "http://127.0.0.1:1/v1",
        "--provider-model", "m", "--provider-timeout", "1"])
    assert code == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is False
    assert payload["error"]
    assert payload["provider_error"]


def test_control_provider_success_still_marks_called_and_ok(capsys):
    def generator(prompt):
        return "provider answer"

    result = execute_skill(SKILL, "hello", generator=generator)
    assert result["reply"] == "provider answer"
    assert result["provider_called"] is True
    assert not result.get("provider_error")
    assert _emit(result) == 0
    assert json.loads(capsys.readouterr().out)["ok"] is True


def test_control_nonempty_exception_message_is_preserved():
    def generator(prompt):
        raise ValueError("boom")

    result = execute_skill(SKILL, "hello", generator=generator)
    assert result["provider_error"] == "boom"
    assert "boom" in result["reply"]


def test_control_template_no_provider_and_empty_answer_unchanged(capsys):
    template = execute_skill(
        {"name": "template", "prompt": "T: {query}", "use_context": False,
         "provider": False}, "hello")
    assert template["reply"] == "T: hello"
    assert template["provider_called"] is False
    assert not template.get("provider_error")
    assert _emit(template) == 0
    assert json.loads(capsys.readouterr().out)["ok"] is True

    fallback = execute_skill(SKILL, "hello", generator=None)
    assert "needs a local provider" in fallback["reply"]
    assert fallback["provider_called"] is False
    assert not fallback.get("provider_error")
    assert _emit(fallback) == 0
    assert json.loads(capsys.readouterr().out)["ok"] is True

    empty = execute_skill(SKILL, "hello", generator=lambda prompt: "")
    assert "returned no answer" in empty["reply"]
    assert empty["provider_called"] is False
    assert not empty.get("provider_error")
    assert _emit(empty) == 0
    assert json.loads(capsys.readouterr().out)["ok"] is True
