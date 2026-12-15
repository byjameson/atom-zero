"""Reference fix for prepared temporal parse_date ISO local date."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '                return datetime.fromisoformat(text.replace("Z", "+00:00")).date()\n'

NEW = (
    '                candidate = (\n'
    '                    text[:-1] + "+00:00"\n'
    '                    if text.endswith(("Z", "z"))\n'
    '                    else text\n'
    '                )\n'
    '                parsed = datetime.fromisoformat(candidate)\n'
    '                if parsed.tzinfo is not None:\n'
    '                    parsed = parsed.astimezone()\n'
    '                return parsed.date()\n'
)


def apply(repo: Path) -> None:
    path = repo / 'src/atomzero/temporal.py'
    text = path.read_text(encoding='utf-8')
    if OLD not in text:
        raise SystemExit('anchor not found: parse_date ISO datetime date')
    path.write_text(text.replace(OLD, NEW, 1), encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print('temporal_parse_date_local_date reference fix applied')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
