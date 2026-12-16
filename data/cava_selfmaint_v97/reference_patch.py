"""Reference fix for prepared briefing build_weekly_review aware generated stamp."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = (
    '    try:\n'
    '        days = max(1, min(int(days), 90))\n'
    '    except (TypeError, ValueError):\n'
    '        days = 7\n'
    '    stamp = (now.strftime("%Y-%m-%d %H:%M")\n'
    '             if isinstance(now, datetime)\n'
    '             else str(now or time.strftime("%Y-%m-%d %H:%M")))\n'
)

NEW = (
    '    try:\n'
    '        days = max(1, min(int(days), 90))\n'
    '    except (TypeError, ValueError):\n'
    '        days = 7\n'
    '    stamp = ((now.astimezone() if now.tzinfo is not None else now)\n'
    '             .strftime("%Y-%m-%d %H:%M")\n'
    '             if isinstance(now, datetime)\n'
    '             else str(now or time.strftime("%Y-%m-%d %H:%M")))\n'
)


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/briefing.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit(
            "anchor not found: build_weekly_review generated stamp")
    if text.count(OLD) != 1:
        raise SystemExit(
            "anchor not unique: build_weekly_review generated stamp")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("briefing_build_weekly_review_generated_aware_local_time reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
