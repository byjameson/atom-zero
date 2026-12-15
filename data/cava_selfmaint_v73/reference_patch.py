"""Reference fix for cava_selfmaint_v73 summarize_ledger timestamp order."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = (
    '        if record["at"] > last_at:\n'
    '            last_at = record["at"]\n'
)

NEW = (
    '        try:\n'
    '            stamp = _format_timestamp(record["at"])\n'
    '        except ValueError:\n'
    '            stamp = str(record["at"])\n'
    '        if stamp > last_at:\n'
    '            last_at = stamp\n'
)


def apply(repo: Path) -> None:
    path = repo / 'src/atomzero/improvement.py'
    text = path.read_text(encoding='utf-8')
    if OLD not in text:
        raise SystemExit('anchor not found: summarize_ledger lexical max')
    path.write_text(text.replace(OLD, NEW, 1), encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print('cava_selfmaint_v73 reference fix applied')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
