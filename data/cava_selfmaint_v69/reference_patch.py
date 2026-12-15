"""Reference fix for the cava_selfmaint_v69 aware now conversion issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = (
    '    if isinstance(now, datetime):\n'
    '        anchor = now.replace(tzinfo=None)\n'
    '    else:\n'
)

NEW = (
    '    if isinstance(now, datetime):\n'
    '        anchor = (now.astimezone().replace(tzinfo=None)\n'
    '                  if now.tzinfo is not None else now)\n'
    '    else:\n'
)


def apply(repo: Path) -> None:
    path = repo / 'src/atomzero/briefing.py'
    text = path.read_text(encoding='utf-8')
    if OLD not in text:
        raise SystemExit('anchor not found: build_weekly_review aware now')
    path.write_text(text.replace(OLD, NEW, 1), encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print('cava_selfmaint_v69 reference fix applied')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
