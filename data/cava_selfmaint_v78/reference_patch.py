"""Reference fix for prepared weekly archive keep_split instant ordering."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = (
    '            ordered = sorted(\n'
    '                self.reports,\n'
    '                key=lambda item: str(item.get("exported_at", "")),\n'
    '                reverse=True)\n'
)

NEW = (
    '            from datetime import datetime, timezone\n'
    '            parsed = []\n'
    '            for entry in self.reports:\n'
    '                raw = str(entry.get("exported_at", "") or "").strip()\n'
    '                if raw.endswith(("Z", "z")):\n'
    '                    raw = raw[:-1] + "+00:00"\n'
    '                try:\n'
    '                    moment = datetime.fromisoformat(raw)\n'
    '                except ValueError:\n'
    '                    stamp = float("-inf")\n'
    '                else:\n'
    '                    if moment.tzinfo is None:\n'
    '                        moment = moment.replace(tzinfo=timezone.utc)\n'
    '                    stamp = moment.timestamp()\n'
    '                parsed.append((stamp, entry))\n'
    '            ordered = [\n'
    '                entry for _, entry in sorted(\n'
    '                    parsed, key=lambda pair: pair[0], reverse=True)]\n'
)


def apply(repo: Path) -> None:
    path = repo / 'src/atomzero/weekly_reports.py'
    text = path.read_text(encoding='utf-8')
    if OLD not in text:
        raise SystemExit('anchor not found: WeeklyReportArchive._keep_split sorted')
    path.write_text(text.replace(OLD, NEW, 1), encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print('weekly_keep_split_instant_order reference fix applied')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
