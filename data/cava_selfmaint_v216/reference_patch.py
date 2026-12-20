"""Reference fix for add_teacher_note non-string metadata validation.

Target: src/atomzero/teacher_notes.py:add_teacher_note (top-level function),
selected lines 27:29 at HEAD 6aa52237 (product code unchanged since 6a91d711).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    teacher = str(teacher or "manual").strip() or "manual"
    model = str(model or "").strip()
    topic = str(topic or "").strip()
'''

NEW_BLOCK = '''    for label, value in (
            ("teacher", teacher), ("model", model),
            ("topic", topic), ("source_url", source_url)):
        if value is not None and not isinstance(value, str):
            raise ValueError(f"{label} must be a string")
    teacher = str(teacher or "manual").strip() or "manual"
    model = str(model or "").strip()
    topic = str(topic or "").strip()
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/teacher_notes.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: add_teacher_note metadata")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: add_teacher_note metadata")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("teacher_notes metadata type validation fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
