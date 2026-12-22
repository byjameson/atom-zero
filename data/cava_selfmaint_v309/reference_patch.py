"""Reference fix for instruction_check._word_forms sibilant plurals.

Target: src/atomzero/instruction_check.py:_word_forms lines 67:72.
The singular/plural helper handled -y/-ies and stripped -es/-s from a plural
requirement, but never added -es for singular sibilants (class -> classes,
box -> boxes, bus -> buses, match -> matches, dish -> dishes). Add the regular
-es form before the existing plural stripping logic.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    if value.endswith("es") and len(value) > 2:
        forms.add(value[:-2])
    if value.endswith("s") and len(value) > 2:
        forms.add(value[:-1])
    else:
        forms.add(value + "s")
'''

NEW_BLOCK = r'''    if value.endswith(("s", "x", "z", "ch", "sh")):
        forms.add(value + "es")
    if value.endswith("es") and len(value) > 2:
        forms.add(value[:-2])
    if value.endswith("s") and len(value) > 2:
        forms.add(value[:-1])
    elif not value.endswith(("s", "x", "z", "ch", "sh")):
        forms.add(value + "s")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/instruction_check.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: instruction_check._word_forms count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("instruction_check._word_forms sibilant plural fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
