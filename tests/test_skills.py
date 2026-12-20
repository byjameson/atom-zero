import json
from pathlib import Path

import pytest

from atomzero.agent_runtime import AgentSession
from atomzero.doc_memory import DocMemory
from atomzero.skills import (
    ChainRecipeRegistry, SkillError, SkillRegistry, _validate_recipe,
    _validate_skill, execute_chain_recipe, execute_skill, main, render_skill)


def write_skill(folder, name, **overrides):
    data = {
        "name": name,
        "description": "test skill",
        "triggers": [name.replace("-", " ")],
        "prompt": "Request: {query}\nContext:\n{context}",
        "use_context": True,
        "max_chunks": 3,
        "provider": True,
    }
    data.update(overrides)
    path = folder / f"{name}.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def write_recipe(folder, name, steps, carry_context=True):
    chain_dir = folder / "chains"
    chain_dir.mkdir(exist_ok=True)
    path = chain_dir / f"{name}.json"
    path.write_text(json.dumps({
        "name": name,
        "description": "test recipe",
        "steps": steps,
        "carry_context": carry_context,
    }), encoding="utf-8")
    return path


def test_chain_recipe_registry_and_execution(tmp_path):
    write_skill(tmp_path, "first", provider=False, triggers=["first"],
                prompt="A: {context}")
    write_skill(tmp_path, "second", provider=False, triggers=["second"],
                prompt="B previous: {previous}")
    write_recipe(tmp_path, "recipe-1", ["first", "second"])
    skills = SkillRegistry.from_dir(tmp_path)
    chains = ChainRecipeRegistry.from_skills_dir(tmp_path)
    assert chains.list()[0]["name"] == "recipe-1"
    recipe = chains.get("recipe-1")
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("notes/launch.txt", "The launch code is L-7781.")
    result = execute_chain_recipe(
        recipe, "launch code", skills, docs)
    assert result["recipe"] == "recipe-1"
    assert "B previous: A:" in result["reply"]
    no_carry = execute_chain_recipe(
        recipe, "launch code", skills, docs, carry_context=False)
    assert "L-7781" not in no_carry["reply"]
    with pytest.raises(SkillError):
        chains.get("missing")
    docs.close()


def test_chain_recipe_validation(tmp_path):
    chain_dir = tmp_path / "chains"
    chain_dir.mkdir()
    (chain_dir / "bad.json").write_text(
        json.dumps({"name": "bad", "steps": []}), encoding="utf-8")
    with pytest.raises(SkillError):
        ChainRecipeRegistry.from_skills_dir(tmp_path)


def test_cli_recipes_and_recipe_run(tmp_path, capsys):
    write_skill(tmp_path, "first", provider=False, triggers=["first"],
                prompt="A: {context}")
    write_skill(tmp_path, "second", provider=False, triggers=["second"],
                prompt="B previous: {previous}")
    write_recipe(tmp_path, "recipe-1", ["first", "second"])
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("notes/launch.txt", "The launch code is L-7781.")
    docs.close()
    assert main(["--dir", str(tmp_path), "recipes"]) == 0
    recipes = json.loads(capsys.readouterr().out)
    assert recipes[0]["name"] == "recipe-1"
    assert main([
        "--dir", str(tmp_path), "recipe", "recipe-1", "launch code",
        "--docs", str(tmp_path / "docs.db")]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["recipe"] == "recipe-1"
    assert "B previous: A:" in result["reply"]


def test_skill_registry_loads_matches_and_renders(tmp_path):
    write_skill(tmp_path, "daily-brief")
    write_skill(tmp_path, "daily", triggers=["daily"])
    registry = SkillRegistry.from_dir(tmp_path)
    assert len(registry.list()) == 2
    skill = registry.match("please give me a daily brief")
    assert skill["name"] == "daily-brief"
    prompt = render_skill(
        skill, "daily brief",
        [{"chunk": "The launch code is L-7781.", "source": "launch.txt",
          "title": "Launch", "page": 1, "section": ""}])
    assert "daily brief" in prompt
    assert "The launch code is L-7781." in prompt
    assert "launch.txt" in prompt


def test_skill_registry_rejects_invalid_files(tmp_path):
    (tmp_path / "bad.json").write_text("{", encoding="utf-8")
    with pytest.raises(SkillError):
        SkillRegistry.from_dir(tmp_path)
    (tmp_path / "bad.json").write_text(json.dumps({
        "name": "bad", "triggers": ["bad"], "prompt": ""}), encoding="utf-8")
    with pytest.raises(SkillError):
        SkillRegistry.from_dir(tmp_path)
    (tmp_path / "bad.json").write_text(json.dumps({
        "name": "bad", "triggers": ["re:["], "prompt": "x"}), encoding="utf-8")
    with pytest.raises(SkillError):
        SkillRegistry.from_dir(tmp_path)


def test_agent_skill_uses_provider_and_local_context(tmp_path):
    write_skill(tmp_path, "daily-brief")
    registry = SkillRegistry.from_dir(tmp_path)
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("notes/launch.txt", "The launch code is L-7781.",
                  title="Launch")
    prompts = []

    def generator(prompt):
        prompts.append(prompt)
        return "Provider answer."

    agent = AgentSession(
        "skill-1", tmp_path / "memory.json", docs=docs,
        generator=generator, skills=registry)
    result = agent.chat("daily brief launch code")
    assert result["reply"] == "Provider answer."
    assert result["skill"] == "daily-brief"
    assert result["tool_calls"][0]["name"] == "skill"
    assert result["sources"][0]["source"] == "notes/launch.txt"
    assert "L-7781" in result["evidence"][0]["snippet"]
    assert "L-7781" in prompts[0]
    docs.close()


def test_agent_skill_without_provider_and_template_mode(tmp_path):
    write_skill(tmp_path, "daily-brief")
    registry = SkillRegistry.from_dir(tmp_path)
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("notes/launch.txt", "The launch code is L-7781.")
    agent = AgentSession(
        "skill-2", tmp_path / "memory.json", docs=docs, skills=registry)
    missing = agent.chat("daily brief launch code")
    assert "needs a local provider" in missing["reply"]
    docs.close()

    write_skill(tmp_path, "template", provider=False,
                triggers=["template"], prompt="Template: {context}")
    registry = SkillRegistry.from_dir(tmp_path)
    docs = DocMemory(tmp_path / "docs2.db")
    docs.add_text("notes/launch.txt", "The launch code is L-7781.")
    agent = AgentSession(
        "skill-3", tmp_path / "memory2.json", docs=docs, skills=registry)
    template = agent.chat("template launch code")
    assert template["reply"].startswith("Template:")
    assert "L-7781" in template["reply"]
    docs.close()


def test_execute_skill_provider_template_and_fallback(tmp_path):
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("notes/launch.txt", "The launch code is L-7781.",
                  title="Launch")
    provider_skill = {
        "name": "provider", "prompt": "Provider: {context} {query}",
        "use_context": True, "max_chunks": 2, "provider": True,
    }
    calls = []

    def generator(prompt):
        calls.append(prompt)
        return "Provider answer."

    result = execute_skill(provider_skill, "launch code", docs, generator)
    assert result["reply"] == "Provider answer."
    assert result["provider_called"] is True
    assert result["sources"][0]["source"] == "notes/launch.txt"
    assert "L-7781" in calls[0]

    def must_not_call(prompt):
        raise AssertionError("template mode called the provider")

    template_skill = {
        "name": "template", "prompt": "Template: {context}",
        "use_context": True, "max_chunks": 2, "provider": False,
    }
    template = execute_skill(
        template_skill, "launch code", docs, must_not_call)
    assert template["reply"].startswith("Template:")
    assert "L-7781" in template["reply"]
    assert template["provider_called"] is False

    fallback = execute_skill(
        provider_skill, "launch code", docs, None)
    assert "needs a local provider" in fallback["reply"]
    assert fallback["provider_called"] is False
    assert fallback["sources"][0]["source"] == "notes/launch.txt"
    docs.close()


def test_execute_chain_passes_previous_output(tmp_path):
    from atomzero.skills import execute_chain

    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("notes/launch.txt", "The launch code is L-7781.")
    write_skill(tmp_path, "first", provider=False, triggers=["first"],
                prompt="A: {context}")
    write_skill(tmp_path, "second", provider=False, triggers=["second"],
                prompt="B previous: {previous}")
    registry = SkillRegistry.from_dir(tmp_path)
    result = execute_chain(
        registry, ["first", "second"], "launch code", docs)
    assert result["chain"] == ["first", "second"]
    assert "L-7781" in result["steps"][0]["reply"]
    assert "B previous: A:" in result["steps"][1]["reply"]
    assert "L-7781" in result["steps"][1]["reply"]
    assert result["provider_calls"] == 0
    assert result["weights_changed"] is False
    docs.close()


def test_execute_chain_no_carry_and_validates(tmp_path):
    from atomzero.skills import execute_chain

    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("notes/launch.txt", "The launch code is L-7781.")
    write_skill(tmp_path, "first", provider=False, triggers=["first"],
                prompt="A: {context}")
    write_skill(tmp_path, "second", provider=False, triggers=["second"],
                prompt="B previous: {previous}")
    registry = SkillRegistry.from_dir(tmp_path)
    result = execute_chain(
        registry, ["first", "second"], "launch code", docs,
        carry_context=False)
    assert "L-7781" not in result["steps"][1]["reply"]
    with pytest.raises(SkillError):
        execute_chain(registry, ["missing"], "launch code", docs)
    with pytest.raises(SkillError):
        execute_chain(registry, [], "launch code", docs)
    docs.close()


def test_skills_cli_chain(tmp_path, capsys):
    write_skill(tmp_path, "first", provider=False, triggers=["first"],
                prompt="A: {context}")
    write_skill(tmp_path, "second", provider=False, triggers=["second"],
                prompt="B previous: {previous}")
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("notes/launch.txt", "The launch code is L-7781.")
    docs.close()
    code = main([
        "--dir", str(tmp_path), "chain", "launch code",
        "--skills", "first,second", "--docs", str(tmp_path / "docs.db")])
    assert code == 0
    result = json.loads(capsys.readouterr().out)
    assert result["chain"] == ["first", "second"]
    assert "B previous: A:" in result["reply"]
    assert "L-7781" in result["reply"]


def test_skills_cli_run_template(tmp_path, capsys):
    write_skill(tmp_path, "template", provider=False,
                triggers=["template"], prompt="CLI template: {context}")
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("notes/launch.txt", "The launch code is L-7781.")
    docs.close()
    code = main([
        "--dir", str(tmp_path), "run", "template", "launch code",
        "--docs", str(tmp_path / "docs.db")])
    assert code == 0
    result = json.loads(capsys.readouterr().out)
    assert result["ok"] is True
    assert result["provider_called"] is False
    assert "L-7781" in result["reply"]


def test_skills_cli_list_and_validate(tmp_path, capsys):
    write_skill(tmp_path, "daily-brief")
    assert main(["--dir", str(tmp_path), "validate"]) == 0
    assert json.loads(capsys.readouterr().out)["skills"] == 1
    assert main(["--dir", str(tmp_path), "list"]) == 0
    listed = json.loads(capsys.readouterr().out)
    assert listed[0]["name"] == "daily-brief"


def test_render_skill_does_not_resubstitute_placeholders():
    from atomzero.skills import render_skill

    prompt = render_skill(
        {"prompt": "Q={query}"}, "{context}",
        [{"chunk": "SECRET DOC TEXT", "source": "s.txt", "title": "t"}])
    assert prompt == "Q={context}"
    chained = render_skill(
        {"prompt": "{context} | {query}"}, "q",
        [{"chunk": "keep {previous} literal", "source": "s", "title": "t"}],
        previous="STEP1")
    assert chained == "- keep {previous} literal (source: s) | q"


def test_string_booleans_are_read_as_written():
    from pathlib import Path as _Path

    from atomzero.skills import _validate_recipe, _validate_skill

    skill = _validate_skill(
        {"name": "x", "triggers": ["ab"], "prompt": "p",
         "provider": "false", "enabled": "false"}, _Path("x.json"))
    assert skill["provider"] is False
    assert skill["enabled"] is False
    recipe = _validate_recipe(
        {"name": "r", "steps": ["a", "b"], "carry_context": "false"},
        _Path("r.json"))
    assert recipe["carry_context"] is False
    with pytest.raises(ValueError):
        _validate_skill(
            {"name": "x", "triggers": ["ab"], "prompt": "p",
             "enabled": "maybe"}, _Path("x.json"))


def test_match_works_on_a_constructed_registry():
    from atomzero.skills import SkillRegistry

    registry = SkillRegistry(
        [{"name": "x", "prompt": "p", "triggers": ["alpha"]}])
    assert registry.match("alpha")["name"] == "x"
    assert registry.match("beta") is None


def test_match_skips_disabled_skills():
    import re

    from atomzero.skills import SkillRegistry

    registry = SkillRegistry(
        [{"name": "x", "prompt": "p", "enabled": False, "triggers": ["alpha"],
          "_compiled": [re.compile("alpha")]}])
    assert registry.match("alpha") is None


def test_chain_carries_context_into_a_prompt_without_query():
    from atomzero.skills import SkillRegistry, execute_chain

    registry = SkillRegistry([
        {"name": "a", "prompt": "A: {query}", "use_context": False,
         "provider": False},
        {"name": "b", "prompt": "B fixed", "use_context": False,
         "provider": False},
    ])
    result = execute_chain(registry, ["a", "b"], "hello")
    assert "A: hello" in result["steps"][1]["reply"]


def test_cli_provider_failure_exits_nonzero(tmp_path, capsys):
    import json as _json

    from atomzero.skills import main

    directory = tmp_path / "skills"
    directory.mkdir()
    (directory / "y.json").write_text(_json.dumps({
        "name": "y", "triggers": ["hello"], "prompt": "P: {query}"}),
        encoding="utf-8")
    code = main(["--dir", str(directory), "run", "y", "hello",
                 "--provider-url", "http://127.0.0.1:1/v1",
                 "--provider-model", "m", "--provider-timeout", "2"])
    assert code == 1
    payload = _json.loads(capsys.readouterr().out)
    assert payload["ok"] is False
    assert payload["error"]


def test_cli_success_exits_zero(tmp_path, capsys):
    import json as _json

    from atomzero.skills import main

    directory = tmp_path / "skills"
    directory.mkdir()
    (directory / "x.json").write_text(_json.dumps({
        "name": "x", "triggers": ["hello"], "prompt": "P: {query}",
        "provider": False}), encoding="utf-8")
    assert main(["--dir", str(directory), "run", "x", "hello"]) == 0
    payload = _json.loads(capsys.readouterr().out)
    assert payload["ok"] is True


def _skill_payload(**overrides):
    data = {
        "name": "bad-bool",
        "triggers": ["bad bool"],
        "prompt": "P: {query}",
        "use_context": True,
        "max_chunks": 3,
        "provider": True,
    }
    data.update(overrides)
    return data


def test_from_dir_invalid_boolean_raises_skill_error(tmp_path):
    (tmp_path / "bad.json").write_text(
        json.dumps(_skill_payload(enabled="maybe")), encoding="utf-8")
    with pytest.raises(SkillError):
        SkillRegistry.from_dir(tmp_path)


def test_from_skills_dir_invalid_recipe_boolean_raises_skill_error(tmp_path):
    chains = tmp_path / "chains"
    chains.mkdir()
    (chains / "bad.json").write_text(json.dumps({
        "name": "bad-recipe",
        "steps": ["a", "b"],
        "carry_context": "sometimes",
    }), encoding="utf-8")
    with pytest.raises(SkillError):
        ChainRecipeRegistry.from_skills_dir(tmp_path)


def test_cli_validate_invalid_boolean_returns_json_error(tmp_path, capsys):
    (tmp_path / "bad.json").write_text(
        json.dumps(_skill_payload(provider="maybe")), encoding="utf-8")
    code = main(["--dir", str(tmp_path), "validate"])
    captured = capsys.readouterr()
    assert code == 1
    payload = json.loads(captured.out)
    assert payload["ok"] is False
    assert "boolean" in payload["error"]
    assert captured.err == ""


def test_valid_booleans_and_direct_validation_still_work(tmp_path):
    (tmp_path / "good.json").write_text(
        json.dumps(_skill_payload(enabled="false", provider="no")),
        encoding="utf-8")
    assert SkillRegistry.from_dir(tmp_path).skills == []
    skill = _validate_skill(
        _skill_payload(enabled="true", use_context="0"),
        Path("good.json"))
    assert skill["enabled"] is True
    assert skill["use_context"] is False
    with pytest.raises(ValueError):
        _validate_skill(_skill_payload(enabled="maybe"), Path("bad.json"))
    with pytest.raises(ValueError):
        _validate_recipe(
            {"name": "r", "steps": ["a"], "carry_context": "maybe"},
            Path("r.json"))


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


"""Hidden tests for skills._validate_skill name type validation."""

import json
from pathlib import Path

import pytest

from atomzero.skills import SkillError, SkillRegistry, _validate_skill


def payload(name):
    return {"name": name, "triggers": ["ab"], "prompt": "P: {query}"}


@pytest.mark.parametrize("bad", [None, 123, -5, True, False, 0])
def test_validate_skill_rejects_non_string_names(bad):
    with pytest.raises(SkillError):
        _validate_skill(payload(bad), Path("bad.json"))


@pytest.mark.parametrize("bad", [None, 123, -5, True, False, 0])
def test_from_dir_rejects_non_string_names(tmp_path, bad):
    (tmp_path / "bad.json").write_text(
        json.dumps(payload(bad)), encoding="utf-8")
    with pytest.raises(SkillError):
        SkillRegistry.from_dir(tmp_path)


def test_control_valid_string_names_trim_and_load(tmp_path):
    skill = _validate_skill(payload(" daily_brief-1 "), Path("good.json"))
    assert skill["name"] == "daily_brief-1"
    (tmp_path / "good.json").write_text(
        json.dumps(payload("daily-brief")), encoding="utf-8")
    registry = SkillRegistry.from_dir(tmp_path)
    assert [item["name"] for item in registry.list()] == ["daily-brief"]


@pytest.mark.parametrize("bad", ["", "   ", "bad name", "bad.name", "x" * 65])
def test_control_string_name_validation_is_unchanged(bad):
    with pytest.raises(SkillError):
        _validate_skill(payload(bad), Path("bad.json"))


def test_control_other_skill_validation_is_unchanged():
    with pytest.raises(SkillError):
        _validate_skill(
            {"name": "good", "triggers": [], "prompt": "p"},
            Path("bad.json"))
    with pytest.raises(SkillError):
        _validate_skill(
            {"name": "good", "triggers": ["ab"], "prompt": ""},
            Path("bad.json"))
    with pytest.raises(SkillError):
        _validate_skill(
            {"name": "good", "triggers": ["ab"], "prompt": "p",
             "enabled": "maybe"},
            Path("bad.json"))
    skill = _validate_skill(
        {"name": "good", "triggers": ["ab"], "prompt": "p",
         "provider": "false", "use_context": "0"},
        Path("good.json"))
    assert skill["provider"] is False
    assert skill["use_context"] is False


"""Hidden tests for skills._validate_recipe non-string name validation."""

import json
from pathlib import Path

import pytest

from atomzero.skills import ChainRecipeRegistry, SkillError, _validate_recipe


def recipe_payload(name):
    return {"name": name, "steps": ["alpha", "beta"]}


@pytest.mark.parametrize("bad", [None, 123, -5, True, False, 0])
def test_validate_recipe_rejects_non_string_names(bad):
    with pytest.raises(SkillError):
        _validate_recipe(recipe_payload(bad), Path("bad.json"))


@pytest.mark.parametrize("bad", [None, 123, -5, True, False, 0])
def test_recipe_registry_rejects_non_string_names(tmp_path, bad):
    chains = tmp_path / "chains"
    chains.mkdir()
    (chains / "bad.json").write_text(
        json.dumps({"name": bad, "steps": ["alpha"]}), encoding="utf-8")
    with pytest.raises(SkillError):
        ChainRecipeRegistry.from_skills_dir(tmp_path)


def test_control_valid_string_names_trim_and_load(tmp_path):
    recipe = _validate_recipe(
        {"name": " flow-1 ", "steps": ["alpha"], "carry_context": "false"},
        Path("flow.json"))
    assert recipe["name"] == "flow-1"
    assert recipe["carry_context"] is False
    assert recipe["steps"] == [{"name": "alpha", "query": ""}]

    chains = tmp_path / "chains"
    chains.mkdir()
    (chains / "flow.json").write_text(
        json.dumps({"name": "flow-1", "steps": ["alpha"]}),
        encoding="utf-8")
    registry = ChainRecipeRegistry.from_skills_dir(tmp_path)
    assert [item["name"] for item in registry.list()] == ["flow-1"]


@pytest.mark.parametrize(
    "bad", ["", "   ", "bad name", "bad.name", "x" * 65])
def test_control_string_name_validation_is_unchanged(bad):
    with pytest.raises(SkillError):
        _validate_recipe(recipe_payload(bad), Path("bad.json"))


def test_control_steps_and_boolean_validation_unchanged():
    with pytest.raises(SkillError):
        _validate_recipe({"name": "r", "steps": []}, Path("bad.json"))
    with pytest.raises(SkillError):
        _validate_recipe(
            {"name": "r", "steps": ["a"], "carry_context": "maybe"},
            Path("bad.json"))
