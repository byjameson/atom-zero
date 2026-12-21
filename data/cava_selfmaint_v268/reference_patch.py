"""Reference fix for CavaAgent.respond cancel/permit turns intercepting memory queries.

Target: src/atomzero/cava_agent.py:CavaAgent.respond (def lines 82-138;
bug line 101). A cancel/permit turn that produces no transition was already
observed, but then fell through to memory_answer, which can intercept words
such as "rule"/"decision" as a state query. Skip memory_answer whenever the
turn was already observed as a cancel/permit turn.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''        memory_reply = self.memory_answer(text, session_id=session_id)
'''

NEW_BLOCK = '''        memory_reply = (
            None if result is not None
            else self.memory_answer(text, session_id=session_id))
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/cava_agent.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: cava_agent CavaAgent.respond")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: cava_agent CavaAgent.respond")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("cava_agent CavaAgent.respond cancel/permit memory-query fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
