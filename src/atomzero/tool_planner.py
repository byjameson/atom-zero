"""Constrained tool-plan validation and execution.

This is an allowlisted executor, not free-form model planning. A caller (the
UI, a test, or a future provider-assisted planner) submits a small JSON plan;
this module rejects unknown tools/arguments, caps the plan at three steps and
requires explicit confirmation before any side effect.

The 49.2M core does not choose these steps. That boundary is deliberate: a
small model can propose a plan later, but it cannot bypass this validator.
"""
from __future__ import annotations

import inspect
import json
from datetime import datetime, timezone

MAX_STEPS = 3

TOOL_SPECS = {
    "time": {"side_effect": False, "args": ()},
    "calculator": {"side_effect": False, "args": ("expression",)},
    "search_docs": {"side_effect": False, "args": ("query", "k")},
    "evidence": {"side_effect": False, "args": ("source", "page", "section")},
    "task_list": {"side_effect": False, "args": ()},
    "task_add": {"side_effect": True, "args": ("text",)},
    "task_complete": {"side_effect": True, "args": ("id",)},
    "research": {"side_effect": True, "args": ("query",)},
}


class ToolPlanError(ValueError):
    """Raised for an invalid plan or an unsafe tool invocation."""


def _text(value, name: str, maximum: int, required: bool = True) -> str:
    if not isinstance(value, str):
        raise ToolPlanError(f"{name} must be a string")
    value = value.strip()
    if required and not value:
        raise ToolPlanError(f"{name} is required")
    if len(value) > maximum:
        raise ToolPlanError(f"{name} is too long (max {maximum} chars)")
    if any((ord(ch) < 32 and ch not in "\n\t") or ord(ch) == 127
           for ch in value):
        raise ToolPlanError(f"{name} contains control characters")
    return value


def _integer(value, name: str, minimum: int = 1,
             maximum: int = 1_000_000) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ToolPlanError(f"{name} must be an integer")
    if value < minimum or value > maximum:
        raise ToolPlanError(
            f"{name} must be between {minimum} and {maximum}")
    return value


def _validate_args(tool: str, raw) -> dict:
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise ToolPlanError("args must be an object")
    allowed = set(TOOL_SPECS[tool]["args"])
    unknown = set(raw) - allowed
    if unknown:
        raise ToolPlanError(
            f"unknown argument(s) for {tool}: {', '.join(sorted(str(item) for item in unknown))}")
    if tool == "calculator":
        return {"expression": _text(raw.get("expression"), "expression", 80)}
    if tool == "search_docs":
        args = {"query": _text(raw.get("query"), "query", 500)}
        if "k" in raw:
            args["k"] = _integer(raw["k"], "k", 1, 10)
        return args
    if tool == "evidence":
        args = {"source": _text(raw.get("source"), "source", 512)}
        if "page" in raw and raw["page"] not in (None, ""):
            args["page"] = _integer(raw["page"], "page", 1)
        if "section" in raw and raw["section"] not in (None, ""):
            args["section"] = _text(
                raw["section"], "section", 200, required=False)
        return args
    if tool == "task_add":
        return {"text": _text(raw.get("text"), "text", 500)}
    if tool == "task_complete":
        return {"id": _integer(raw.get("id"), "id", 1, 1_000_000)}
    if tool == "research":
        return {"query": _text(raw.get("query"), "query", 300)}
    return {}


def validate_plan(steps) -> list[dict]:
    """Validate and normalize a plan; fail closed on any unknown field."""
    if not isinstance(steps, list) or not steps:
        raise ToolPlanError("steps must be a non-empty list")
    if len(steps) > MAX_STEPS:
        raise ToolPlanError(f"a plan may contain at most {MAX_STEPS} steps")
    plan = []
    for index, raw in enumerate(steps, start=1):
        if not isinstance(raw, dict):
            raise ToolPlanError(f"step {index} must be an object")
        unknown = set(raw) - {"tool", "args"}
        if unknown:
            raise ToolPlanError(
                f"step {index} has unknown field(s): "
                f"{', '.join(sorted(str(item) for item in unknown))}")
        tool = raw.get("tool")
        if not isinstance(tool, str) or tool not in TOOL_SPECS:
            raise ToolPlanError(f"step {index} has an unknown tool: {tool!r}")
        plan.append({"tool": tool, "args": _validate_args(tool, raw.get("args"))})
    return plan


def preview_plan(steps) -> list[dict]:
    plan = validate_plan(steps)
    return [{
        "tool": step["tool"],
        "args": step["args"],
        "side_effect": bool(TOOL_SPECS[step["tool"]]["side_effect"]),
    } for step in plan]


PLANNER_INSTRUCTION = (
    "You are a constrained tool planner. Return only one JSON object with "
    "a non-empty 'steps' list. Each step must be an object with 'tool' and "
    "'args'. Use only these tools and arguments:\n"
    "{tools}\n"
    "Do not execute anything. Do not add a confirmation or prose."
)


def planner_prompt(request: str) -> str:
    """Build the provider prompt; the output is still untrusted."""
    request = _text(request, "request", 1_000)
    tools = json.dumps(TOOL_SPECS, ensure_ascii=False, sort_keys=True)
    return (PLANNER_INSTRUCTION.format(tools=tools)
            + "\n\nUser request: " + request)


def _extract_json(payload):
    if isinstance(payload, (dict, list)):
        return payload
    if not isinstance(payload, str):
        raise ToolPlanError("provider must return JSON text or an object")
    first = None
    index = 0
    while index < len(payload):
        char = payload[index]
        if char in "[{":
            try:
                value, end = json.JSONDecoder().raw_decode(payload[index:])
            except ValueError:
                pass
            else:
                if isinstance(value, dict) and "steps" in value:
                    return value
                if first is None:
                    first = value
                index += end
                continue
        index += 1
    if first is not None:
        return first
    raise ToolPlanError("provider did not return valid JSON")


def propose_plan(provider, request: str) -> list[dict]:
    """Ask a provider for a plan and validate it. Never executes the plan.

    The provider is untrusted: unknown tools, arguments, extra fields and
    overlong plans are rejected by ``validate_plan``. A caller must still use
    ``execute_plan(..., confirm=True)`` for any side effect.
    """
    if not callable(provider):
        raise ToolPlanError("provider must be callable")
    prompt = planner_prompt(request)
    try:
        raw = provider(prompt)
    except Exception as exc:
        raise ToolPlanError(f"provider failed: {exc}") from exc
    try:
        value = _extract_json(raw)
    except RecursionError as exc:
        raise ToolPlanError(
            "provider returned JSON nested too deeply") from exc
    if isinstance(value, dict):
        if set(value) != {"steps"}:
            raise ToolPlanError("provider plan must contain only 'steps'")
        value = value["steps"]
    return validate_plan(value)



def _check_safety(session, text: str) -> None:
    safety = getattr(session, "safety", None)
    if safety is None:
        return
    verdict = safety.check(text)
    if verdict is not None:
        raise ToolPlanError("request blocked by the optional safety filter")


def _execute_step(session, step: dict):
    tool = step["tool"]
    args = step["args"]
    if tool == "time":
        return {
            "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "local": datetime.now().isoformat(timespec="seconds"),
        }
    if tool == "calculator":
        from atomzero.agent_runtime import calculate

        expression = args["expression"]
        return {"expression": expression, "value": calculate(expression)}
    if tool == "search_docs":
        _check_safety(session, args["query"])
        if "k" in args and "k" in inspect.signature(
                session._search_docs).parameters:
            return session._search_docs(args["query"], k=args["k"])
        return session._search_docs(args["query"])
    if tool == "evidence":
        docs = getattr(session, "docs", None)
        if docs is None:
            raise ToolPlanError("no document memory configured")
        return docs.source_evidence(
            args["source"], page=args.get("page"),
            section=args.get("section", ""))
    if tool == "task_list":
        return {"tasks": list(session.human.data.get("tasks", []))}
    if tool == "task_add":
        _check_safety(session, args["text"])
        tid = session.human.add_task(args["text"])
        return {"id": tid, "text": args["text"]}
    if tool == "task_complete":
        completed = session.human.complete_task(args["id"])
        if not completed:
            raise ToolPlanError(f"task not found: {args['id']}")
        return {"id": args["id"], "completed": True}
    if tool == "research":
        _check_safety(session, args["query"])
        return session._research(args["query"])
    raise ToolPlanError(f"unknown tool: {tool}")  # pragma: no cover


def _record_plan_run(session, result: dict) -> dict:
    """Let an auditable session record the attempt without changing the result."""
    recorder = getattr(session, "record_plan_run", None)
    if callable(recorder):
        try:
            recorder(result)
        except Exception:
            pass
    return result


def execute_plan(session, steps, confirm: bool = False) -> dict:
    """Execute a validated plan; side effects require ``confirm=True``.

    If any step has a side effect and confirmation is missing, nothing is
    executed. This avoids a half-applied plan. Only the literal boolean
    ``True`` confirms; other truthy values such as ``1`` or ``"false"`` are
    treated as missing confirmation.
    """
    confirmed = confirm is True
    plan = validate_plan(steps)
    preview = [{
        "tool": step["tool"],
        "args": step["args"],
        "side_effect": bool(TOOL_SPECS[step["tool"]]["side_effect"]),
    } for step in plan]
    side_effects = [step for step in preview if step["side_effect"]]
    if side_effects and not confirmed:
        return _record_plan_run(session, {
            "status": "confirmation_required",
            "confirm": False,
            "plan": preview,
            "side_effects": side_effects,
            "results": [],
        })
    results = []
    if (any(step["tool"] == "evidence" for step in plan)
            and getattr(session, "docs", None) is None):
        # Reject up front: running the earlier steps would leave a
        # half-applied plan behind.
        return _record_plan_run(session, {
            "status": "error",
            "confirm": confirmed,
            "plan": preview,
            "results": [],
            "error": "evidence: no document memory configured",
        })
    human = getattr(session, "human", None)
    human_data = getattr(human, "data", None)
    tasks = (human_data.get("tasks", [])
             if isinstance(human_data, dict) else [])
    known_ids = set()
    for task in tasks:
        try:
            known_ids.add(int(task.get("id")))
        except (AttributeError, OverflowError, TypeError, ValueError):
            continue
    try:
        next_id = (int(human_data.get("next_task", 0))
                   if isinstance(human_data, dict) else None)
    except (OverflowError, TypeError, ValueError):
        next_id = None
    for step in plan:
        if step["tool"] == "task_add" and next_id is not None:
            known_ids.add(next_id)
            next_id += 1
        elif (step["tool"] == "task_complete"
                and step["args"]["id"] not in known_ids):
            return _record_plan_run(session, {
                "status": "error",
                "confirm": confirmed,
                "plan": preview,
                "results": [],
                "error": (f"task_complete: task not found: "
                          f"{step['args']['id']}"),
            })
    for step in plan:
        try:
            value = _execute_step(session, step)
        except Exception as exc:
            return _record_plan_run(session, {
                "status": "error",
                "confirm": confirmed,
                "plan": preview,
                "results": results,
                "error": f"{step['tool']}: {exc}",
            })
        results.append({"tool": step["tool"], "result": value})
    return _record_plan_run(session, {
        "status": "ok",
        "confirm": confirmed,
        "plan": preview,
        "results": results,
    })
