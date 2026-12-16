"""Reference fix for the over-greedy name fact pattern."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = r"""    patterns = [
        ("name", r"\bmy name is ([A-Za-z][\w .'-]{0,40})"),
        ("likes", r"\bi (?:like|love) ([^.!?\n]{1,80})"),
        ("location", r"\bi live in ([^.!?\n]{1,80})"),
        ("work", r"\bi work (?:as|at) ([^.!?\n]{1,80})"),
        ("note", r"\bremember that ([^.!?\n]{1,120})"),
    ]
"""

NEW = r"""    patterns = [
        ("name", r"\bmy name is ([A-Za-z][\w'-]*(?-i:\s+[A-Z][\w'-]*){0,2})"),
        ("likes", r"\bi (?:like|love) ([^.!?\n]{1,80})"),
        ("location", r"\bi live in ([^.!?\n]{1,80})"),
        ("work", r"\bi work (?:as|at) ([^.!?\n]{1,80})"),
        ("note", r"\bremember that ([^.!?\n]{1,120})"),
    ]
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/chat_human.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: extract_facts patterns")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: extract_facts patterns")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("chat_human_name_fact_boundary reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
