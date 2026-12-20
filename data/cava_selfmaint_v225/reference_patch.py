"""Reference fix for agent_bridge.build_task_packet action field types.

Target: src/atomzero/agent_bridge.py:build_task_packet (top-level function),
complete function lines 78:127 at HEAD 170ff509 / 69aadd5b.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''def build_task_packet(
    action: dict,
    *,
    allowed_files,
    checks,
    repository: str = ".",
    role: str = "Implementer",
    constraints=None,
) -> dict:
    """Build a content-light task packet for an external coding agent."""
    if not isinstance(action, dict):
        raise ValueError("action must be an object")
    action_id = str(action.get("action_id") or "").strip()
    kind = str(action.get("kind") or "").strip()
    if not action_id or not kind:
        raise ValueError("action_id and kind are required")
    if action.get("requires_human") is not True:
        raise ValueError("action must require human approval")
    files = _strings(allowed_files, "allowed_files")
    for path in files:
        _repository_relative(path, "allowed file")
    check_list = _strings(checks, "checks")
    for check in check_list:
        _check_entry(check)
    constraint_list = (
        list(DEFAULT_CONSTRAINTS) if constraints is None
        else _strings(constraints, "constraints"))
    title = str(action.get("title") or kind.replace("_", " ").capitalize())
    detail = str(action.get("detail") or "").strip()
    acceptance = str(action.get("acceptance") or "").strip()
    if not acceptance:
        raise ValueError("action.acceptance is required")
    return {
        "packet_version": PACKET_VERSION,
        "role": str(role or "Implementer"),
        "repository": str(repository or "."),
        "action_id": action_id,
        "kind": kind,
        "title": title,
        "goal": detail or title,
        "acceptance": acceptance,
        "allowed_files": files,
        "checks": check_list,
        "constraints": constraint_list,
        "requires_human": True,
        "auto_start": False,
        "handoff": "external_agent_harness_only",
        "weights_changed": False,
        "method": "deterministic_agent_task_packet_v1",
    }
'''

NEW_BLOCK = '''def build_task_packet(
    action: dict,
    *,
    allowed_files,
    checks,
    repository: str = ".",
    role: str = "Implementer",
    constraints=None,
) -> dict:
    """Build a content-light task packet for an external coding agent."""
    if not isinstance(action, dict):
        raise ValueError("action must be an object")
    raw_action_id = action.get("action_id")
    raw_kind = action.get("kind")
    if not isinstance(raw_action_id, str) or not isinstance(raw_kind, str):
        raise ValueError("action_id and kind must be strings")
    action_id = raw_action_id.strip()
    kind = raw_kind.strip()
    if not action_id or not kind:
        raise ValueError("action_id and kind are required")
    if action.get("requires_human") is not True:
        raise ValueError("action must require human approval")
    files = _strings(allowed_files, "allowed_files")
    for path in files:
        _repository_relative(path, "allowed file")
    check_list = _strings(checks, "checks")
    for check in check_list:
        _check_entry(check)
    constraint_list = (
        list(DEFAULT_CONSTRAINTS) if constraints is None
        else _strings(constraints, "constraints"))
    raw_title = action.get("title")
    if raw_title is not None and not isinstance(raw_title, str):
        raise ValueError("action.title must be a string")
    raw_detail = action.get("detail")
    if raw_detail is not None and not isinstance(raw_detail, str):
        raise ValueError("action.detail must be a string")
    raw_acceptance = action.get("acceptance")
    if not isinstance(raw_acceptance, str):
        raise ValueError("action.acceptance must be a string")
    title = str(raw_title or kind.replace("_", " ").capitalize())
    detail = str(raw_detail or "").strip()
    acceptance = raw_acceptance.strip()
    if not acceptance:
        raise ValueError("action.acceptance is required")
    return {
        "packet_version": PACKET_VERSION,
        "role": str(role or "Implementer"),
        "repository": str(repository or "."),
        "action_id": action_id,
        "kind": kind,
        "title": title,
        "goal": detail or title,
        "acceptance": acceptance,
        "allowed_files": files,
        "checks": check_list,
        "constraints": constraint_list,
        "requires_human": True,
        "auto_start": False,
        "handoff": "external_agent_harness_only",
        "weights_changed": False,
        "method": "deterministic_agent_task_packet_v1",
    }
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/agent_bridge.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: build_task_packet")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: build_task_packet")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("agent_bridge build_task_packet type validation fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
