"""Reference fix for escalation._format_timestamp UTC range overflow.

Target: src/atomzero/escalation.py:_format_timestamp lines 324:327.
An aware datetime or offset ISO string near the year boundary can overflow
``astimezone(timezone.utc)`` and leak OverflowError (or OSError) instead of
the documented ValueError. Wrap the UTC conversion like
improvement._format_timestamp and raise ValueError.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    stamp = stamp.astimezone(timezone.utc)
    return stamp.isoformat().replace("+00:00", "Z")
'''

NEW_BLOCK = r'''    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    try:
        stamp = stamp.astimezone(timezone.utc)
    except (OSError, OverflowError) as exc:
        raise ValueError(
            "now is outside the supported UTC date range") from exc
    return stamp.isoformat().replace("+00:00", "Z")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/escalation.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: escalation._format_timestamp count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("escalation._format_timestamp UTC overflow fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
