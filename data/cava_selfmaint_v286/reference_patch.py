"""Reference fix for chat_human._parse_due huge day-offset overflow.

Target: src/atomzero/chat_human.py:_parse_due (lines 62-64 at base HEAD).
The parser catches only ValueError from date.fromisoformat. For an 'in N days'
or 'N days' value whose N is too large for timedelta (e.g. 9999999999) or too
long for int conversion, date.today() + timedelta(days=N) or int() raises
OverflowError/ValueError, leaking through ChatHuman.reschedule_task and chat
response parsing instead of returning '' for an unparseable due date.
Catch OverflowError/ValueError and return ''.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    match = re.fullmatch(r"(?:in\\s+)?(\\d+)\\s+days?", value)
    if match:
        return (date.today() + timedelta(days=int(match.group(1)))).isoformat()
'''

NEW_BLOCK = '''    match = re.fullmatch(r"(?:in\\s+)?(\\d+)\\s+days?", value)
    if match:
        try:
            return (
                date.today() + timedelta(days=int(match.group(1)))
            ).isoformat()
        except (OverflowError, ValueError):
            return ""
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/chat_human.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: _parse_due timedelta return")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: _parse_due timedelta return")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("chat_human._parse_due overflow fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
