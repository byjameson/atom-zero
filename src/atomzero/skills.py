"""Declarative local skills for shaping Atom Zero without editing core code.

A skill is a JSON file in ``data/skills`` (or another directory):

    {
      "name": "daily-brief",
      "description": "Turn local context into a short daily brief.",
      "triggers": ["daily brief", "brief me"],
      "system": "You are a concise local planning assistant.",
      "prompt": "Use the local context below...\\n\\nContext:\\n{context}\\n\\nRequest: {query}",
      "use_context": true,
      "max_chunks": 4,
      "provider": true
    }

Skills are declarative: they cannot execute arbitrary code. They can read local
retrieval context and call the configured provider. Users remain responsible
for the skills they write and for the provider they point at.
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from pathlib import Path

from atomzero import __version__
from atomzero.doc_memory import best_snippet, format_citation


class SkillError(ValueError):
    pass


def _boolean(value, name: str) -> bool:
    """Strict boolean: real booleans or the usual true/false strings."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        text = value.strip().lower()
        if text in ("true", "1", "yes"):
            return True
        if text in ("false", "0", "no"):
            return False
    raise SkillError(f"{name} must be a boolean")


def _validate_skill(data, path: Path) -> dict:
    if not isinstance(data, dict):
        raise SkillError(f"{path.name}: skill must be a JSON object")
    raw_name = data.get("name")
    if not isinstance(raw_name, str):
        raise SkillError(f"{path.name}: name must be a string")
    name = raw_name.strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", name):
        raise SkillError(f"{path.name}: name must match [A-Za-z0-9_-]{{1,64}}")
    triggers = data.get("triggers")
    if not isinstance(triggers, list) or not triggers:
        raise SkillError(f"{path.name}: triggers must be a non-empty list")
    compiled = []
    clean_triggers = []
    for trigger in triggers:
        trigger = str(trigger or "").strip()
        if len(trigger) < 2 or len(trigger) > 120:
            raise SkillError(
                f"{path.name}: each trigger must be 2-120 chars")
        if trigger.lower().startswith("re:"):
            pattern = trigger[3:].strip()
            try:
                compiled.append(re.compile(pattern, re.IGNORECASE))
            except re.error as exc:
                raise SkillError(
                    f"{path.name}: invalid regex trigger: {exc}") from exc
        else:
            compiled.append(re.compile(re.escape(trigger), re.IGNORECASE))
        clean_triggers.append(trigger)
    prompt = str(data.get("prompt") or "").strip()
    if not prompt:
        raise SkillError(f"{path.name}: prompt is required")
    raw_max_chunks = data.get("max_chunks", 4)
    if isinstance(raw_max_chunks, bool) or not isinstance(raw_max_chunks, int):
        raise SkillError(f"{path.name}: max_chunks must be an integer")
    max_chunks = max(1, min(raw_max_chunks, 12))
    return {
        "name": name,
        "description": str(data.get("description") or "")[:300],
        "triggers": clean_triggers,
        "prompt": prompt,
        "system": str(data.get("system") or "")[:1000],
        "use_context": _boolean(
            data.get("use_context", True), "use_context"),
        "max_chunks": max_chunks,
        "provider": _boolean(data.get("provider", True), "provider"),
        "enabled": _boolean(data.get("enabled", True), "enabled"),
        "path": str(path),
        "_compiled": compiled,
    }


class SkillRegistry:
    def __init__(self, skills: list[dict] | None = None,
                 directory: str = ""):
        self.skills = copy.deepcopy(skills) if skills else []
        self.directory = str(directory)

    @classmethod
    def from_dir(cls, directory: str | Path) -> "SkillRegistry":
        folder = Path(directory).expanduser()
        if not folder.exists():
            return cls([], str(folder))
        if not folder.is_dir():
            raise SkillError(f"skills path is not a directory: {folder}")
        skills = []
        names = set()
        for path in sorted(folder.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8-sig"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise SkillError(f"{path.name}: {exc}") from exc
            skill = _validate_skill(data, path)
            if skill["name"] in names:
                raise SkillError(f"duplicate skill name: {skill['name']}")
            names.add(skill["name"])
            if skill["enabled"]:
                skills.append(skill)
        return cls(skills, str(folder))

    def match(self, text: str) -> dict | None:
        value = str(text or "")
        best = None
        best_length = 0
        for skill in self.skills:
            if not skill.get("enabled", True):
                continue
            compiled = skill.get("_compiled")
            if compiled is None:
                compiled = [
                    (re.compile(str(trigger)[3:].strip(), re.IGNORECASE)
                     if str(trigger).lower().startswith("re:")
                     else re.compile(re.escape(str(trigger)), re.IGNORECASE))
                    for trigger in skill.get("triggers", [])]
            for pattern in compiled:
                match = pattern.search(value)
                if match and len(match.group(0)) > best_length:
                    best = skill
                    best_length = len(match.group(0))
        return copy.deepcopy(best)

    def list(self) -> list[dict]:
        return [json.loads(json.dumps(
            {key: value for key, value in skill.items()
             if not key.startswith("_")}))
            for skill in self.skills]


def render_skill(skill: dict, query: str, hits: list[dict],
                 max_chars: int = 6000, previous: str = "") -> str:
    context = []
    for hit in hits[:int(skill.get("max_chunks", 4))]:
        context.append(
            f"- {best_snippet(query, hit.get('chunk', ''))} "
            f"(source: {format_citation(hit)})")
    block = "\n".join(context) if context else "(no local context found)"
    prompt = str(skill.get("prompt", ""))
    values = {"query": str(query), "context": block,
              "previous": str(previous or "")}
    prompt = re.sub(r"\{(query|context|previous)\}",
                    lambda match: values[match.group(1)], prompt)
    if isinstance(max_chars, int) and max_chars < 0:
        return ""
    return prompt[:max_chars]


def execute_skill(skill: dict, query: str, docs=None,
                  generator=None, previous: str = "") -> dict:
    """Execute one skill by explicit name/query.

    Provider, template and no-provider fallback all share this function so the
    CLI, HTTP endpoint and chat path cannot drift apart.
    """
    query = str(query or "").strip()
    if not query:
        raise SkillError("query is required")
    hits = []
    if skill.get("use_context", True) and docs is not None:
        hits = docs.search(
            query, k=int(skill.get("max_chunks", 4)), diverse=True)
    prompt = render_skill(skill, query, hits, previous=previous)
    system = str(skill.get("system") or "").strip()
    if system:
        prompt = f"{system}\n\n{prompt}"
    sources = []
    evidence = []
    for hit in hits:
        source = {
            "source": hit.get("source", ""),
            "title": hit.get("title", ""),
            "kind": hit.get("kind", "document"),
            "verified": bool(hit.get("verified", True)),
        }
        if source not in sources:
            sources.append(source)
        evidence.append({
            "source": hit.get("source", ""),
            "title": hit.get("title", ""),
            "page": hit.get("page"),
            "section": hit.get("section", ""),
            "snippet": best_snippet(query, hit.get("chunk", "")),
        })
    base = {
        "tool_calls": [{"name": "skill", "skill": skill["name"]}],
        "sources": sources,
        "evidence": evidence,
        "skill": skill["name"],
        "prompt": prompt,
        "provider_called": False,
    }
    if not skill.get("provider", True):
        return {"reply": prompt, **base}
    if generator is None:
        return {
            "reply": (f"Skill '{skill['name']}' needs a local provider. "
                      "Start Atom Zero with --provider or configure an "
                      "OpenAI-compatible endpoint."),
            **base,
        }
    try:
        answer = generator(prompt)
    except Exception as exc:
        failure = str(exc) or type(exc).__name__
        return {"reply": f"Skill provider failed: {failure}",
                "provider_error": failure, **base}
    if not answer:
        return {"reply": f"Skill '{skill['name']}' returned no answer.",
                **base}
    return {"reply": str(answer), **base, "provider_called": True}


def _normalize_chain_steps(steps) -> list[dict]:
    if not isinstance(steps, list) or not steps:
        raise SkillError("steps must be a non-empty list")
    if len(steps) > 6:
        raise SkillError("a chain supports at most 6 steps")
    normalized = []
    for step in steps:
        if isinstance(step, str):
            name = step.strip()
            query = ""
        elif isinstance(step, dict):
            name = str(step.get("name") or step.get("skill") or "").strip()
            query = str(step.get("query") or "").strip()
        else:
            raise SkillError("each step must be a skill name or object")
        if not name:
            raise SkillError("each step needs a skill name")
        normalized.append({"name": name, "query": query})
    return normalized


def execute_chain(registry, steps, query: str, docs=None, generator=None,
                   carry_context: bool = True) -> dict:
    """Run skills in order, explicitly passing the previous reply forward.

    If a later step query contains ``{previous}``, the placeholder is replaced
    with the previous reply. Otherwise the previous reply is appended as a
    labelled block when ``carry_context`` is true.
    """
    if registry is None:
        raise SkillError("skills are not configured")
    query = str(query or "").strip()
    if not query:
        raise SkillError("query is required")
    normalized = _normalize_chain_steps(steps)
    by_name = {skill["name"]: skill for skill in registry.skills}
    missing = [step["name"] for step in normalized
               if step["name"] not in by_name]
    if missing:
        raise SkillError("unknown skill(s): " + ", ".join(missing))
    results = []
    sources = []
    evidence = []
    provider_calls = 0
    previous = ""
    for index, step in enumerate(normalized):
        skill = by_name[step["name"]]
        step_query = step["query"] or query
        uses_previous = "{previous}" in str(skill.get("prompt", ""))
        if index and carry_context:
            if "{previous}" in step_query:
                step_query = step_query.replace("{previous}", previous)
            elif not uses_previous:
                step_query += (
                    f"\n\nPrevious step ({results[-1]['skill']}) output:\n"
                    f"{previous}")
        elif "{previous}" in step_query:
            step_query = step_query.replace("{previous}", "")
        call_skill = skill
        template = str(skill.get("prompt", ""))
        if (index and carry_context and not uses_previous
                and "{query}" not in template):
            # The prompt ignores {query}, so the labelled block appended above
            # would never be rendered; hand the previous reply over directly.
            call_skill = dict(skill)
            call_skill["prompt"] = (
                template + f"\n\nPrevious step ({results[-1]['skill']}) "
                "output:\n{previous}")
        result = execute_skill(
            call_skill, step_query, docs, generator,
            previous=previous if carry_context else "")
        provider_calls += 1 if result.get("provider_called") else 0
        for source in result.get("sources", []):
            if source not in sources:
                sources.append(source)
        for item in result.get("evidence", []):
            if item not in evidence:
                evidence.append(item)
        results.append({
            "skill": skill["name"],
            "query": step_query,
            "reply": result.get("reply", ""),
            "provider_called": bool(result.get("provider_called")),
            "provider_error": result.get("provider_error", ""),
            "sources": result.get("sources", []),
            "evidence": result.get("evidence", []),
        })
        previous = result.get("reply", "")
    return {
        "chain": [step["name"] for step in normalized],
        "steps": results,
        "reply": results[-1]["reply"] if results else "",
        "sources": sources,
        "evidence": evidence,
        "provider_calls": provider_calls,
        "provider_error": next(
            (step["provider_error"] for step in reversed(results)
             if step["provider_error"]), ""),
        "carry_context": bool(carry_context),
        "weights_changed": False,
    }


def _validate_recipe(data, path: Path) -> dict:
    if not isinstance(data, dict):
        raise SkillError(f"{path.name}: recipe must be a JSON object")
    raw_name = data.get("name")
    if not isinstance(raw_name, str):
        raise SkillError(f"{path.name}: recipe name must be a string")
    name = raw_name.strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", name):
        raise SkillError(
            f"{path.name}: recipe name must match [A-Za-z0-9_-]{{1,64}}")
    steps = _normalize_chain_steps(data.get("steps"))
    return {
        "name": name,
        "description": str(data.get("description") or "")[:300],
        "steps": steps,
        "carry_context": _boolean(
            data.get("carry_context", True), "carry_context"),
        "path": str(path),
    }


class ChainRecipeRegistry:
    """Named chain recipes stored under ``<skills>/chains``."""

    def __init__(self, recipes: list[dict] | None = None,
                 directory: str = ""):
        self.recipes = copy.deepcopy(recipes) if recipes else []
        self.directory = str(directory)

    @classmethod
    def from_skills_dir(cls, skills_dir: str | Path) -> "ChainRecipeRegistry":
        folder = Path(skills_dir).expanduser() / "chains"
        if not folder.exists():
            return cls([], str(folder))
        if not folder.is_dir():
            raise SkillError(f"chains path is not a directory: {folder}")
        recipes = []
        names = set()
        for path in sorted(folder.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8-sig"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise SkillError(f"{path.name}: {exc}") from exc
            recipe = _validate_recipe(data, path)
            if recipe["name"] in names:
                raise SkillError(f"duplicate recipe name: {recipe['name']}")
            names.add(recipe["name"])
            recipes.append(recipe)
        return cls(recipes, str(folder))

    def list(self) -> list[dict]:
        return [{
            "name": recipe["name"],
            "description": recipe["description"],
            "steps": json.loads(json.dumps(recipe["steps"])),
            "carry_context": recipe["carry_context"],
            "path": recipe["path"],
        } for recipe in self.recipes]

    def get(self, name: str) -> dict:
        name = str(name or "").strip()
        for recipe in self.recipes:
            if recipe["name"] == name:
                return json.loads(json.dumps(recipe))
        raise SkillError(f"recipe not found: {name}")


def execute_chain_recipe(recipe: dict, query: str, skill_registry,
                         docs=None, generator=None,
                         carry_context: bool | None = None) -> dict:
    if not isinstance(recipe, dict):
        raise SkillError("recipe is required")
    carry = (recipe.get("carry_context", True)
             if carry_context is None else bool(carry_context))
    result = execute_chain(
        skill_registry, recipe.get("steps", []), query, docs, generator,
        carry_context=carry)
    result["recipe"] = recipe.get("name", "")
    result["recipe_description"] = recipe.get("description", "")
    result["carry_context"] = carry
    return result


def _emit(result: dict) -> int:
    """Print one CLI result, failing when the provider failed."""
    error = str(result.get("provider_error", "") or "")
    payload = {"ok": not error, **result}
    if error:
        payload["error"] = error
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0 if not error else 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="atomzero-skills",
        description="List and validate declarative Atom Zero skills.")
    parser.add_argument("--version", action="version",
                        version=f"atomzero-skills {__version__}")
    parser.add_argument("--dir", default="data/skills")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="list enabled skills")
    sub.add_parser("validate", help="validate every skill file")
    show = sub.add_parser("show", help="show one skill")
    show.add_argument("name")
    run = sub.add_parser("run", help="run one skill by name and query")
    run.add_argument("name")
    run.add_argument("query")
    run.add_argument("--docs", default="data/atomzero_demo.db")
    run.add_argument("--provider-url", default="")
    run.add_argument("--provider-model", default="")
    run.add_argument("--provider-label", default="openai-compatible")
    run.add_argument("--provider-timeout", type=int, default=60)
    chain = sub.add_parser(
        "chain", help="run several skills in order with context passing")
    chain.add_argument("query")
    chain.add_argument("--skills", required=True,
                       help="comma-separated skill names")
    chain.add_argument("--docs", default="data/atomzero_demo.db")
    chain.add_argument("--no-carry-context", action="store_true")
    chain.add_argument("--provider-url", default="")
    chain.add_argument("--provider-model", default="")
    chain.add_argument("--provider-label", default="openai-compatible")
    chain.add_argument("--provider-timeout", type=int, default=60)
    recipes = sub.add_parser("recipes", help="list named chain recipes")
    recipe = sub.add_parser("recipe", help="run a named chain recipe")
    recipe.add_argument("name")
    recipe.add_argument("query")
    recipe.add_argument("--docs", default="data/atomzero_demo.db")
    recipe.add_argument("--no-carry-context", action="store_true")
    recipe.add_argument("--provider-url", default="")
    recipe.add_argument("--provider-model", default="")
    recipe.add_argument("--provider-label", default="openai-compatible")
    recipe.add_argument("--provider-timeout", type=int, default=60)
    args = parser.parse_args(argv)
    if (args.cmd in ("run", "chain", "recipe")
            and args.provider_url and not args.provider_model):
        print("warning: --provider-url is ignored without "
              "--provider-model", file=sys.stderr)
    try:
        registry = SkillRegistry.from_dir(args.dir)
    except SkillError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, indent=2))
        return 1
    if args.cmd == "validate":
        print(json.dumps({
            "ok": True,
            "directory": registry.directory,
            "skills": len(registry.skills),
        }, indent=2))
        return 0
    if args.cmd == "show":
        for skill in registry.list():
            if skill["name"] == args.name:
                print(json.dumps(skill, indent=2, ensure_ascii=False))
                return 0
        print(json.dumps({"ok": False, "error": "skill not found"}, indent=2))
        return 1
    if args.cmd == "recipes":
        try:
            chains = ChainRecipeRegistry.from_skills_dir(args.dir)
        except SkillError as exc:
            print(json.dumps({"ok": False, "error": str(exc)}, indent=2))
            return 1
        print(json.dumps(chains.list(), indent=2, ensure_ascii=False))
        return 0
    if args.cmd == "recipe":
        try:
            chains = ChainRecipeRegistry.from_skills_dir(args.dir)
            recipe = chains.get(args.name)
        except SkillError as exc:
            print(json.dumps({"ok": False, "error": str(exc)}, indent=2))
            return 1
        docs = None
        try:
            if Path(args.docs).exists():
                from atomzero.doc_memory import DocMemory
                docs = DocMemory(args.docs)
            generator = None
            if args.provider_url and args.provider_model:
                from atomzero.teacher_provider import TeacherProvider
                provider = TeacherProvider(
                    args.provider_url, args.provider_model,
                    timeout=args.provider_timeout,
                    label=args.provider_label)
                generator = lambda prompt: provider.ask(
                    prompt, max_tokens=512)
            try:
                result = execute_chain_recipe(
                    recipe, args.query, registry, docs, generator,
                    carry_context=(False if args.no_carry_context else None))
            except SkillError as exc:
                print(json.dumps({"ok": False, "error": str(exc)},
                                 indent=2))
                return 1
            return _emit(result)
        finally:
            if docs is not None:
                docs.close()
    if args.cmd == "chain":
        names = [item.strip() for item in args.skills.split(",")
                 if item.strip()]
        docs = None
        try:
            if Path(args.docs).exists():
                from atomzero.doc_memory import DocMemory
                docs = DocMemory(args.docs)
            generator = None
            if args.provider_url and args.provider_model:
                from atomzero.teacher_provider import TeacherProvider
                provider = TeacherProvider(
                    args.provider_url, args.provider_model,
                    timeout=args.provider_timeout,
                    label=args.provider_label)
                generator = lambda prompt: provider.ask(
                    prompt, max_tokens=512)
            try:
                result = execute_chain(
                    registry, names, args.query, docs, generator,
                    carry_context=not args.no_carry_context)
            except SkillError as exc:
                print(json.dumps({"ok": False, "error": str(exc)},
                                 indent=2))
                return 1
            return _emit(result)
        finally:
            if docs is not None:
                docs.close()
    if args.cmd == "run":
        skill = next(
            (item for item in registry.skills
             if item["name"] == args.name), None)
        if skill is None:
            print(json.dumps(
                {"ok": False, "error": "skill not found"}, indent=2))
            return 1
        docs = None
        try:
            if Path(args.docs).exists():
                from atomzero.doc_memory import DocMemory
                docs = DocMemory(args.docs)
            generator = None
            if args.provider_url and args.provider_model:
                from atomzero.teacher_provider import TeacherProvider
                provider = TeacherProvider(
                    args.provider_url, args.provider_model,
                    timeout=args.provider_timeout,
                    label=args.provider_label)
                generator = lambda prompt: provider.ask(
                    prompt, max_tokens=512)
            try:
                result = execute_skill(
                    skill, args.query, docs, generator)
            except SkillError as exc:
                print(json.dumps({"ok": False, "error": str(exc)},
                                 indent=2))
                return 1
            return _emit(result)
        finally:
            if docs is not None:
                docs.close()
    print(json.dumps(registry.list(), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
