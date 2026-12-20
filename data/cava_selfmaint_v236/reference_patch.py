"""Reference fix for instruction_repair._truncate_sentences boundaries.

Target: src/atomzero/instruction_repair.py:_truncate_sentences (lines 96:112),
selected block lines 101:103 at HEAD cd2b5d81.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    seen = 0
    chunk_start = 0
    for match in _SENTENCE_END_RE.finditer(text):
'''

NEW_BLOCK = '''    seen = 0
    chunk_start = 0
    boundary = re.compile(
        r"[.!?]+(?=(?:[\\"')\\]\\u2019\\u201d])*(?:\\s|$))")
    for match in boundary.finditer(text):
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/instruction_repair.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: truncate_sentences boundary")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: truncate_sentences boundary")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("instruction_repair sentence boundary fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
