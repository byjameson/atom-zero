"""Reference fix for prepared briefing aware datetime today local date."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '        return now.date().isoformat()\n'

NEW = (
    '        if now.tzinfo is not None:\n'
    '            return now.astimezone().date().isoformat()\n'
    '        return now.date().isoformat()\n'
)


def apply(repo: Path) -> None:
    path = repo / 'src/atomzero/briefing.py'
    text = path.read_text(encoding='utf-8')
    if OLD not in text:
        raise SystemExit('anchor not found: _today_from_now datetime branch')
    path.write_text(text.replace(OLD, NEW, 1), encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print('briefing_today_from_now_datetime_local_date reference fix applied')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
