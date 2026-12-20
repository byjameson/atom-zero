"""Reference fix for priority.score_task aware-now UTC normalization.

Target: src/atomzero/priority.py:score_task (top-level function),
selected lines 108:110 at HEAD 6a25fecd / 0c9ee158.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
'''

NEW_BLOCK = '''    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    else:
        now = now.astimezone(timezone.utc)
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/priority.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: score_task now normalization")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: score_task now normalization")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("priority score_task aware-now UTC fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
