"""Reference fix for ChatHuman.add_task duplicate task IDs.

Target: src/atomzero/chat_human.py:ChatHuman.add_task (lines 343-344 at base
HEAD). add_task trusts the persisted next_task counter verbatim. After
import_memory() of a payload with tasks but no/too-small next_task (or a stale
hand-edited memory file), add_task returns an ID that already exists and then
increments next_task, corrupting task identity. Compute the next ID as at
least max(existing task ids)+1 and recover from a non-integer next_task.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''        tid = int(self.data.get("next_task", 1))
        self.data["next_task"] = tid + 1
'''

NEW_BLOCK = '''        try:
            tid = int(self.data.get("next_task", 1))
        except (TypeError, ValueError, OverflowError):
            tid = 1
        for task in self.data.get("tasks", []):
            if not isinstance(task, dict):
                continue
            try:
                tid = max(tid, int(task.get("id")) + 1)
            except (TypeError, ValueError, OverflowError):
                continue
        self.data["next_task"] = tid + 1
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/chat_human.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: ChatHuman.add_task next_task lines")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: ChatHuman.add_task next_task lines")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("ChatHuman.add_task duplicate-id fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
