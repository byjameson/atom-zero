"""Reference fix for chat_server.Handler._improvement_ledger unicode splitting.

Target: src/atomzero/chat_server.py:Handler._improvement_ledger (lines 6440-6447 at HEAD 63cfc325).
The JSONL reader uses str.splitlines(), which splits valid JSON strings that
contain Unicode line separators such as U+2028, U+2029 and U+0085. Split only
on the JSONL record delimiter "\\n".
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''            for line in path.read_text(encoding="utf-8-sig").splitlines():
'''

NEW_BLOCK = '''            for line in path.read_text(encoding="utf-8-sig").split("\\n"):
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/chat_server.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: _improvement_ledger splitlines")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: _improvement_ledger splitlines")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("chat_server _improvement_ledger JSONL newline-only fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
