"""Reference fix for improvement._format_timestamp UTC conversion overflow.

Target: src/atomzero/improvement.py:_format_timestamp (lines 729-748 at HEAD 63cfc325).
Extreme aware datetimes (or ISO strings with extreme offsets) overflow while
converting to UTC in astimezone(), leaking OverflowError from record_decision
and record_gated_decision instead of raising the documented input ValueError.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    stamp = stamp.astimezone(timezone.utc).replace(microsecond=0)
    return stamp.isoformat().replace("+00:00", "Z")
'''

NEW_BLOCK = '''    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    try:
        stamp = stamp.astimezone(timezone.utc).replace(microsecond=0)
    except (OSError, OverflowError) as exc:
        raise ValueError(
            "now is outside the supported UTC date range") from exc
    return stamp.isoformat().replace("+00:00", "Z")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/improvement.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: _format_timestamp utc conversion")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: _format_timestamp utc conversion")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("improvement _format_timestamp UTC overflow fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
