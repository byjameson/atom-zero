"""Reference fix for add_record consuming a tags iterable twice."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """        record_id = "m_" + uuid.uuid4().hex[:16]
"""

NEW = """        tags = list(tags)
        record_id = "m_" + uuid.uuid4().hex[:16]
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/conversation_memory.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: add_record id")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: add_record id")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("conversation_memory_generator_tags reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
