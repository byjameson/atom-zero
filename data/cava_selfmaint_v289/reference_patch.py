"""Reference fix for escalation._unit_number huge-int overflow.

Target: src/atomzero/escalation.py:_unit_number (base line 134).
_unit_number guards bool/non-numeric inputs and checks math.isfinite, but calls
float(value) directly. A Python int larger than the float range (e.g. 10**400,
valid JSON-derived input) raises OverflowError instead of the documented
ValueError for a value outside [0, 1]. Catch OverflowError and raise the same
ValueError message used by the other invalid shapes.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number between 0 and 1")
    number = float(value)
'''

NEW_BLOCK = '''    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number between 0 and 1")
    try:
        number = float(value)
    except OverflowError as exc:
        raise ValueError(
            f"{name} must be a number between 0 and 1") from exc
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/escalation.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: _unit_number float conversion")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: _unit_number float conversion")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("escalation._unit_number overflow fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
