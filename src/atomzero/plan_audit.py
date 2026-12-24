"""Audit constrained tool plans before execution.

The executor already rejects unknown tools and requires confirmation for side
effects. This module adds a formal, machine-readable audit layer: it reports
side effects, irreversible steps, confirmation requirements and a risk level.
It is the Atom Zero side of the ``AtomZeroToolPlan`` AISC architecture spec.

    python -m atomzero.plan_audit --file plan.json
    python -m atomzero.plan_audit --steps '[{"tool": "time"}]' --json
    python -m atomzero.plan_audit --session memory.json --json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from atomzero.tool_planner import (
    MAX_STEPS, TOOL_SPECS, ToolPlanError, validate_plan)

REVERSIBLE = {
    "time": True,
    "calculator": True,
    "search_docs": True,
    "evidence": True,
    "task_list": True,
    "task_add": False,
    "task_complete": False,
    "research": False,
}


def _issue(code: str, severity: str, message: str) -> dict:
    return {"code": code, "severity": severity, "message": message}


def audit_plan(steps, confirm: bool = False) -> dict:
    """Return a structured audit for a plan without executing it.

    Only the literal boolean ``True`` confirms a plan; other truthy values
    such as ``1`` or ``"false"`` are treated as unconfirmed.
    """
    confirm = confirm is True
    try:
        plan = validate_plan(steps)
    except ToolPlanError as exc:
        return {
            "ok": False,
            "allowed": False,
            "valid": False,
            "confirm": confirm,
            "risk": "blocked",
            "requires_confirmation": False,
            "issues": [_issue("invalid_plan", "high", str(exc))],
            "plan": [],
            "side_effects": [],
            "irreversible": [],
            "guarantees": [],
        }
    preview = [{
        "tool": step["tool"],
        "args": step["args"],
        "side_effect": bool(TOOL_SPECS[step["tool"]]["side_effect"]),
        "reversible": REVERSIBLE.get(step["tool"], False),
    } for step in plan]
    side_effects = [step for step in preview if step["side_effect"]]
    irreversible = [step for step in side_effects if not step["reversible"]]
    issues = []
    if side_effects and not confirm:
        issues.append(_issue(
            "confirmation_required", "high",
            f"{len(side_effects)} side-effect step(s) require explicit "
            "confirmation"))
    if irreversible and not confirm:
        issues.append(_issue(
            "irreversible_unconfirmed", "high",
            f"{len(irreversible)} irreversible step(s) are not confirmed"))
    if len(plan) > MAX_STEPS:
        issues.append(_issue(
            "step_budget_exceeded", "high",
            f"plan has {len(plan)} steps; maximum is {MAX_STEPS}"))
    risk = ("blocked" if not plan
            else "high" if irreversible
            else "medium" if side_effects
            else "low")
    allowed = bool(plan) and (not side_effects or confirm)
    guarantees = [
        "only allowlisted tools and arguments are accepted",
        f"at most {MAX_STEPS} steps",
    ]
    if side_effects:
        guarantees.append("side effects require explicit confirmation")
    if irreversible:
        guarantees.append("irreversible steps are reported before execution")
    return {
        "ok": True,
        "allowed": allowed,
        "valid": True,
        "confirm": confirm,
        "risk": risk,
        "requires_confirmation": bool(side_effects and not confirm),
        "issues": issues,
        "plan": preview,
        "side_effects": side_effects,
        "irreversible": irreversible,
        "guarantees": guarantees,
    }


def propose_audited_plan(provider, request: str, confirm: bool = False) -> dict:
    """Ask an untrusted provider for a plan, then validate and audit it.

    Returns ``{"plan": ..., "audit": ...}``. The provider output is treated
    as untrusted: it must pass ``validate_plan`` and the audit. This function
    never executes a step; a caller still needs ``execute_plan(...,
    confirm=True)`` after a human confirmation.
    """
    from atomzero.tool_planner import propose_plan

    try:
        plan = propose_plan(provider, request)
    except ToolPlanError as exc:
        blocked = audit_plan([], confirm=confirm)
        blocked["issues"] = [_issue("invalid_plan", "high", str(exc))]
        return {"plan": [], "audit": blocked}
    return {"plan": plan, "audit": audit_plan(plan, confirm=confirm)}


def format_audit(result: dict) -> str:
    lines = [
        f"Tool plan audit: {'ALLOWED' if result['allowed'] else 'BLOCKED'}",
        f"risk: {result['risk']}",
        f"steps: {len(result['plan'])}",
        f"side effects: {len(result['side_effects'])}",
        f"irreversible: {len(result['irreversible'])}",
    ]
    if result["issues"]:
        lines.append("issues:")
        for issue in result["issues"]:
            lines.append(
                f"- {issue['code']} ({issue['severity']}): "
                f"{issue['message']}")
    if result["plan"]:
        lines.append("steps:")
        for index, step in enumerate(result["plan"], start=1):
            lines.append(
                f"{index}. {step['tool']} side_effect="
                f"{step['side_effect']} reversible={step['reversible']}")
    return "\n".join(lines)


def load_session_plan_runs(path: str | Path, limit: int = 20) -> list[dict]:
    """Read the bounded plan-run audit trail from a session memory file."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except RecursionError as exc:
        raise ValueError("session memory is not valid JSON") from exc
    if not isinstance(data, dict):
        raise ValueError("session memory must be a JSON object")
    runs = data.get("plan_runs", [])
    if runs is None:
        runs = []
    if not isinstance(runs, list):
        raise ValueError("plan_runs must be a list")
    limit = max(1, min(int(limit), 20))
    valid = [run for run in runs if isinstance(run, dict)]
    return [dict(run) for run in valid[-limit:]]


def _names(value) -> str:
    if value is None:
        return "-"
    if isinstance(value, str):
        return value or "-"
    if not isinstance(value, (list, tuple)):
        return str(value)
    return ", ".join(str(item) for item in value) or "-"


def format_plan_runs(runs: list[dict]) -> str:
    """Format a plan-run audit trail without tool arguments or outputs."""
    if not runs:
        return "No plan runs recorded."
    lines = [f"Plan runs (newest {len(runs)} kept):"]
    for run in reversed(runs):
        tools = _names(run.get("tools"))
        side = _names(run.get("side_effects"))
        error = run.get("error")
        error_text = str(error)[:120] if error else "-"
        lines.append(
            f"- {run.get('at', '?')} status={run.get('status', '?')} "
            f"confirm={bool(run.get('confirm'))} tools={tools} "
            f"side_effects={side} error={error_text}")
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--file", default="",
                       help="JSON file containing a list of steps")
    group.add_argument("--steps", default="",
                       help="JSON list of steps")
    group.add_argument(
        "--session", default="",
        help="session memory JSON; show its recent plan-run audit trail")
    parser.add_argument("--limit", type=int, default=20,
                        help="history rows to show (1-20)")
    parser.add_argument("--confirm", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.session:
        try:
            runs = load_session_plan_runs(args.session, args.limit)
        except (OSError, ValueError) as exc:
            print(f"atomzero-plan: {exc}", file=sys.stderr)
            return 2
        print(json.dumps(runs, indent=2) if args.json
              else format_plan_runs(runs))
        return 0
    try:
        if args.file:
            raw = json.loads(open(args.file, encoding="utf-8").read())
        elif args.steps:
            raw = json.loads(args.steps)
        else:
            raw = json.loads(sys.stdin.read() or "[]")
    except (OSError, ValueError) as exc:
        print(f"atomzero-plan: {exc}", file=sys.stderr)
        return 2
    result = audit_plan(raw, confirm=args.confirm)
    print(json.dumps(result, indent=2) if args.json else format_audit(result))
    return 0 if result["allowed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
