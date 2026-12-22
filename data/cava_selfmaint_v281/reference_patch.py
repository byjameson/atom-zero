"""Reference fix for AgentSession._preview_delete_task malformed task data.

Target: src/atomzero/agent_runtime.py:AgentSession._preview_delete_task
(lines 1212-1229 at current HEAD). The preview uses a generator expression
that calls int(item.get("id", 0)) and int(tid) without guards, so a malformed
task entry or non-numeric/non-finite task id raises ValueError, AttributeError,
TypeError or OverflowError instead of returning the not-found reply. Skip
malformed entries and treat an unconvertible target id as not found.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''        task = next((item for item in self.human.data.get("tasks", [])
                     if int(item.get("id", 0)) == int(tid)), None)
'''

NEW_BLOCK = '''        tasks = self.human.data.get("tasks", [])
        if not isinstance(tasks, list):
            tasks = []
        try:
            target_id = int(tid)
        except (TypeError, ValueError, OverflowError):
            target_id = None
        task = None
        if target_id is not None:
            for item in tasks:
                if not isinstance(item, dict):
                    continue
                try:
                    item_id = int(item.get("id", 0))
                except (TypeError, ValueError, OverflowError):
                    continue
                if item_id == target_id:
                    task = item
                    break
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/agent_runtime.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: _preview_delete_task task lookup")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: _preview_delete_task task lookup")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("AgentSession._preview_delete_task malformed-data fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
