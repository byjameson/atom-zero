"""Reference fix for tool_planner.execute_plan task_complete preflight.

Target: src/atomzero/tool_planner.py:execute_plan (top-level function),
selected lines 272:284 at HEAD 6a25fecd / dc52d505.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    results = []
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
    for step in plan:
'''

NEW_BLOCK = '''    results = []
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
        except (AttributeError, TypeError, ValueError):
            continue
    try:
        next_id = (int(human_data.get("next_task", 0))
                   if isinstance(human_data, dict) else None)
    except (TypeError, ValueError):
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
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/tool_planner.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: execute_plan preflight")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: execute_plan preflight")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("tool_planner execute_plan task_complete preflight fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
