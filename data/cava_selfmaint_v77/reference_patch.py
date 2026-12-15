"""Reference fix for cava_selfmaint_v77 freshness ISO now local date."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '                return datetime.fromisoformat(candidate).date()\n'

NEW = '                return datetime.fromisoformat(candidate).astimezone().date()\n'


def apply(repo: Path) -> None:
    path = repo / 'src/atomzero/freshness.py'
    text = path.read_text(encoding='utf-8')
    if OLD not in text:
        raise SystemExit('anchor not found: _resolve_now ISO string date')
    path.write_text(text.replace(OLD, NEW, 1), encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print('cava_selfmaint_v77 reference fix applied')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
