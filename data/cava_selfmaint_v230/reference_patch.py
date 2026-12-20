"""Reference fix for identity_router._turns single message mapping handling.

Target: src/atomzero/identity_router.py:_turns (top-level function),
complete function lines 93:104 at HEAD 6a25fecd / 0c9ee158.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''def _turns(messages) -> list[str]:
    if isinstance(messages, str):
        return [messages]
    if not messages:
        return []
    turns = []
    for item in messages:
        if isinstance(item, str):
            turns.append(item)
        elif isinstance(item, dict) and item.get("role") == "user":
            turns.append(str(item.get("content", "")))
    return [turn for turn in turns if turn.strip()]
'''

NEW_BLOCK = '''def _turns(messages) -> list[str]:
    if isinstance(messages, str):
        return [messages]
    if isinstance(messages, dict):
        messages = [messages]
    if not messages:
        return []
    turns = []
    for item in messages:
        if isinstance(item, str):
            turns.append(item)
        elif isinstance(item, dict) and item.get("role") == "user":
            turns.append(str(item.get("content", "")))
    return [turn for turn in turns if turn.strip()]
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/identity_router.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: _turns")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: _turns")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("identity_router _turns single-dict fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
