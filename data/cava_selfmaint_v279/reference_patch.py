"""Reference fix for reliability._format_timestamp UTC overflow.

Target: src/atomzero/reliability.py:_format_timestamp (lines 88-96 at HEAD
188882e9). Converting an extreme aware datetime or offset ISO string to UTC
raises OverflowError; convert that to ValueError instead.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    stamp = stamp.astimezone(timezone.utc).replace(microsecond=0)
    return stamp.isoformat().replace("+00:00", "Z")
'''

NEW_BLOCK = '''    try:
        stamp = stamp.astimezone(timezone.utc).replace(microsecond=0)
    except (OSError, OverflowError) as exc:
        raise ValueError(
            "timestamp is outside the supported UTC date range") from exc
    return stamp.isoformat().replace("+00:00", "Z")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/reliability.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: _format_timestamp UTC conversion")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: _format_timestamp UTC conversion")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("reliability _format_timestamp UTC overflow fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
