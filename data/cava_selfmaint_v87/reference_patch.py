"""Reference fix for prepared proactive due-date offset local date."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '        return date.fromisoformat(text[:10])\n'

NEW = (
    '        parsed = _parse_datetime(text)\n'
    '        if parsed is not None:\n'
    '            return parsed.date()\n'
    '        return date.fromisoformat(text[:10])\n'
)


def apply(repo: Path) -> None:
    path = repo / 'src/atomzero/proactive.py'
    text = path.read_text(encoding='utf-8')
    if OLD not in text:
        raise SystemExit(
            'anchor not found: _parse_due_date date prefix return')
    path.write_text(text.replace(OLD, NEW, 1), encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print('proactive_due_date_offset_local_date reference fix applied')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
