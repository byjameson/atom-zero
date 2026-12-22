"""Reference fix for chat_human.looks_like_question prefix word boundaries.

Target: src/atomzero/chat_human.py:looks_like_question lines 212:213.
The question-start tuple contains bare words such as "what", "who", "how",
"where", "when" and "which", and looks_like_question used startswith() on the
tuple. Statements beginning with "However", "Whatever", "Whoever",
"Whichever", "Whenever" or "Wherever" therefore looked like questions and
were routed to generation / knowledge-gap recording instead of being handled
as normal statements. Match a whole first word (or the multi-word
"tell me about" phrase) instead.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    low = str(text or "").strip().lower()
    return low.endswith("?") or low.startswith(_QUESTION_STARTS)
'''

NEW_BLOCK = r'''    low = str(text or "").strip().lower()
    if low.endswith("?"):
        return True
    return any(
        low.startswith(prefix) if prefix.endswith(" ")
        else low == prefix or low.startswith(prefix + " ")
        for prefix in _QUESTION_STARTS)
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/chat_human.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: looks_like_question count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("chat_human.looks_like_question word-boundary fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
