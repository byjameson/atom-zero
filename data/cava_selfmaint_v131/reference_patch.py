"""Reference fix for a fact-bearing question in chat_human.respond."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """            reply = "I will remember that."
"""

NEW = """            reply = ("I will remember that."
                     if not looks_like_question(text)
                     else self._generate(text))
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/chat_human.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: extracted fact reply")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: extracted fact reply")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("chat_human_fact_question_answer reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
