"""Reference fix for ResearchQueue._load non-UTF-8 queue files.

Target: src/atomzero/research_queue.py:ResearchQueue._load (lines 92-105 at
current HEAD). _load catches OSError and json.JSONDecodeError but not
UnicodeDecodeError from read_text(encoding="utf-8-sig"), so a UTF-16/legacy or
invalid-UTF-8 queue file crashes construction with UnicodeDecodeError instead
of raising the queue's ResearchQueueError like other malformed index files.
Catch UnicodeDecodeError too.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''        try:
            data = json.loads(self.path.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ResearchQueueError(
                f"cannot read research queue: {exc}") from exc
'''

NEW_BLOCK = '''        try:
            data = json.loads(self.path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ResearchQueueError(
                f"cannot read research queue: {exc}") from exc
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/research_queue.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: ResearchQueue._load except tuple")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: ResearchQueue._load except tuple")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("ResearchQueue._load UnicodeDecodeError fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
