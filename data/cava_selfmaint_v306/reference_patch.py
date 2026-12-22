"""Reference fix for skill_tools.parse_exact_skill huge numeric operands.

Target: src/atomzero/skill_tools.py:parse_exact_skill lines 182:186.
The arithmetic branch converts matched digit groups with int() outside the
try/except, so a token over Python's integer string conversion limit raises
ValueError instead of returning None for a malformed/out-of-range prompt.
Move the conversion inside the try and catch ValueError/OverflowError too.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''            nums = [int(value) for value in match.groups()]
            try:
                value = _arith_value(template, nums)
            except SkillToolError:
                return None
'''

NEW_BLOCK = '''            try:
                nums = [int(value) for value in match.groups()]
                value = _arith_value(template, nums)
            except (SkillToolError, ValueError, OverflowError):
                return None
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/skill_tools.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: skill_tools.parse_exact_skill count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("skill_tools.parse_exact_skill numeric conversion fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
