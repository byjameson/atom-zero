"""Reference fix for format_router.route_format refusal ordering.

Target: src/atomzero/format_router.py:route_format
(lines 126:133 at HEAD 04a757f3).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    if _NUMBER_ONLY.search(user_text):
        value = _arith(user_text)
        if value is not None:
            return value
    if not reply or not reply.strip():
        return reply
    if _REFUSAL.search(reply):
        return reply
'''

NEW_BLOCK = '''    if reply and reply.strip() and _REFUSAL.search(reply):
        return reply
    if _NUMBER_ONLY.search(user_text):
        value = _arith(user_text)
        if value is not None:
            return value
    if not reply or not reply.strip():
        return reply
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/format_router.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: route_format refusal order")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: route_format refusal order")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("format_router refusal-before-arithmetic fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
