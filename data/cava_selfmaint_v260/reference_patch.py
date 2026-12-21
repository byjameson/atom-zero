"""Reference fix for evaluation.load_archive Unicode JSONL separators.

Target: src/atomzero/evaluation.py:load_archive
(lines 258:274 at HEAD bc457e96; bug line 264).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    for number, line in enumerate(
            target.read_text(encoding="utf-8-sig").splitlines(), start=1):
'''

NEW_BLOCK = '''    for number, line in enumerate(
            target.read_text(encoding="utf-8-sig").split("\\n"), start=1):
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/evaluation.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: evaluation load_archive splitlines")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit(
            "anchor not unique: evaluation load_archive splitlines")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("evaluation load_archive newline-only split fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
