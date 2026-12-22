"""Reference fix for chat_human._parse_list_task_filters word order.

Target: src/atomzero/chat_human.py:_parse_list_task_filters lines 178:186.
The parser accepted "priority high" as a priority filter and bare "priority"
as a sort shorthand, but for natural "high priority" the trailing word
"priority" fell through to the bare sort-word branch: it set sort=priority
and then the preceding "high" was parsed as a priority filter. As a result
"list tasks high priority" returned priority=high AND sort=priority
("priority first") instead of a priority filter with the default sort.
Handle both word orders before the tag/sort branches while preserving
explicit "priority" sort shorthand and explicit "sort priority".
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''        if (len(tokens) >= 2 and tokens[-2].lower() == "priority"
                and last in priority_words):
            priority = last
            tokens = tokens[:-2]
            continue
        if (len(tokens) >= 2 and tokens[-2].lower() in {"tag", "tags"}):
            tag = last.lstrip("#")
            tokens = tokens[:-2]
            continue
'''

NEW_BLOCK = r'''        if (len(tokens) >= 2 and (
                (tokens[-2].lower() == "priority"
                 and last in priority_words)
                or (tokens[-2].lower() in priority_words
                    and last == "priority"))):
            priority = (tokens[-2].lower() if last == "priority"
                        else last)
            tokens = tokens[:-2]
            continue
        if (len(tokens) >= 2 and tokens[-2].lower() in {"tag", "tags"}):
            tag = last.lstrip("#")
            tokens = tokens[:-2]
            continue
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/chat_human.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: _parse_list_task_filters count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("chat_human._parse_list_task_filters priority word-order fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
