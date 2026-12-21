"""Reference fix for growth_report._load_jsonl unicode line separators.

Target: src/atomzero/growth_report.py:_load_jsonl (line 35 at HEAD 251830f1).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    for number, line in enumerate(raw.splitlines(), start=1):
'''

NEW_BLOCK = '''    for number, line in enumerate(raw.split("\\n"), start=1):
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/growth_report.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: growth_report splitlines")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: growth_report splitlines")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("growth_report JSONL line-splitting fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
