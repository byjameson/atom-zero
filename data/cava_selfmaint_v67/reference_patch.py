"""Reference fix for the cava_selfmaint_v67 timestamp conversion issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = (
    '    if parsed.tzinfo is not None:\n'
    '        parsed = parsed.replace(tzinfo=None)\n'
)

NEW = (
    '    if parsed.tzinfo is not None:\n'
    '        parsed = parsed.astimezone().replace(tzinfo=None)\n'
)


def apply(repo: Path) -> None:
    path = repo / 'src/atomzero/briefing.py'
    text = path.read_text(encoding='utf-8')
    if OLD not in text:
        raise SystemExit('anchor not found: _task_recent tz conversion')
    path.write_text(text.replace(OLD, NEW, 1), encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print('cava_selfmaint_v67 reference fix applied')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
