"""Reference fix for ChatHuman.format_skill count phrase boundary/overflow.

Target: src/atomzero/chat_human.py:ChatHuman.format_skill lines 493:500.
The count phrase regex had no leading word boundary, so words ending in
"count" ("discount to five", "account to three", "recount to five") matched
and returned a count list. The unbounded \d+ target was also passed straight
to int(), so a >4300-digit target raised ValueError from respond(). Require a
word-bounded count phrase and convert numeric targets defensively.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''        match = re.search(
            r"count (?:from one )?to (\d+|one|two|three|four|five|six|"
            r"seven|eight|nine|ten|eleven|twelve)", low)
        if match:
            value = match.group(1)
            n = int(value) if value.isdigit() else numbers.index(value) + 1
            if 1 <= n <= len(numbers):
                return ", ".join(numbers[:n]).capitalize() + "."
'''

NEW_BLOCK = r'''        match = re.search(
            r"\bcount (?:from one )?to (\d+|one|two|three|four|five|six|"
            r"seven|eight|nine|ten|eleven|twelve)\b", low)
        if match:
            value = match.group(1)
            if value.isdigit():
                try:
                    n = int(value)
                except ValueError:
                    n = 0
            else:
                n = numbers.index(value) + 1
            if 1 <= n <= len(numbers):
                return ", ".join(numbers[:n]).capitalize() + "."
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/chat_human.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: ChatHuman.format_skill count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("ChatHuman.format_skill count boundary/overflow fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
