"""Reference fix for cava_selfmaint_v72 summarize_growth timestamp order."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = (
    '        if event["at"] > last_at:\n'
    '            last_at = event["at"]\n'
)

NEW = (
    '        try:\n'
    '            stamp = _format_timestamp(event["at"])\n'
    '        except ValueError:\n'
    '            stamp = str(event["at"])\n'
    '        if stamp > last_at:\n'
    '            last_at = stamp\n'
)


def apply(repo: Path) -> None:
    path = repo / 'src/atomzero/escalation.py'
    text = path.read_text(encoding='utf-8')
    if OLD not in text:
        raise SystemExit('anchor not found: summarize_growth lexical max')
    path.write_text(text.replace(OLD, NEW, 1), encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print('cava_selfmaint_v72 reference fix applied')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
