"""Reference fix for recall_router._turns single-message mapping handling.

Target: src/atomzero/recall_router.py:_turns lines 122:132.
A single chat message mapping passed to route_recall (the same shape accepted
by identity_router and numeric_router) was iterated as a dict, yielding its
keys instead of the user content. Normalize a single mapping to a one-item
list before iterating.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    if isinstance(messages, str):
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

NEW_BLOCK = r'''    if isinstance(messages, str):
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
    path = repo / "src/atomzero/recall_router.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: recall_router._turns count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("recall_router._turns single-message mapping fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
