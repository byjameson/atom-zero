"""Reference fix for scoreboard.load_jsonl Unicode line separators.

Target: src/atomzero/scoreboard.py:load_jsonl
(line 321 at HEAD 430cf257).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''            target.read_text(encoding="utf-8-sig").splitlines(), start=1):
'''

NEW_BLOCK = r'''            target.read_text(encoding="utf-8-sig").split("\n"), start=1):
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/scoreboard.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: scoreboard splitlines")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: scoreboard splitlines")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("scoreboard load_jsonl newline-only fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
