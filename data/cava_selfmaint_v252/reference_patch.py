"""Reference fix for hungry.run_hungry string topics handling.

Target: src/atomzero/hungry.py:run_hungry
(lines 173:177 at HEAD 04a757f3).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    seed_topics = []
    for topic in topics or []:
        value = str(topic or "").strip()
        if value:
            seed_topics.append(value)
'''

NEW_BLOCK = '''    seed_topics = []
    if isinstance(topics, str):
        topics = [topics]
    for topic in topics or []:
        value = str(topic or "").strip()
        if value:
            seed_topics.append(value)
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/hungry.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: hungry seed topics")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: hungry seed topics")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("hungry string-topics fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
