"""Reference fix for prepared weekly largest tie-break instant order."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '                return (size, str(entry.get("exported_at", "")))\n'

NEW = (
    '                from datetime import datetime, timezone\n'
    '                raw = str(entry.get("exported_at", "") or "").strip()\n'
    '                if raw.endswith(("Z", "z")):\n'
    '                    raw = raw[:-1] + "+00:00"\n'
    '                try:\n'
    '                    moment = datetime.fromisoformat(raw)\n'
    '                except ValueError:\n'
    '                    return (size, float("-inf"))\n'
    '                if moment.tzinfo is None:\n'
    '                    moment = moment.replace(tzinfo=timezone.utc)\n'
    '                return (size, moment.timestamp())\n'
)


def apply(repo: Path) -> None:
    path = repo / 'src/atomzero/weekly_reports.py'
    text = path.read_text(encoding='utf-8')
    if OLD not in text:
        raise SystemExit(
            'anchor not found: WeeklyReportArchive.list largest tie-break')
    path.write_text(text.replace(OLD, NEW, 1), encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print('weekly_largest_tiebreak_instant_order reference fix applied')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
