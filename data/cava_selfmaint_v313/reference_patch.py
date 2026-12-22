"""Reference fix for calibrate._as_score numeric overflow handling.

Target: src/atomzero/calibrate.py:_as_score lines 38:44.
An oversized integer score such as 10**400 raises OverflowError from
float(value); _as_score only caught (TypeError, ValueError), so public
calibration APIs leaked OverflowError instead of the documented ValueError.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"invalid score: {value!r}")
    if not math.isfinite(number):
        raise ValueError(f"score must be finite: {value!r}")
    return number
'''

NEW_BLOCK = r'''    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"invalid score: {value!r}")
    if not math.isfinite(number):
        raise ValueError(f"score must be finite: {value!r}")
    return number
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/calibrate.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: calibrate._as_score count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("calibrate._as_score overflow fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
