"""Reference fix for the cava_selfmaint_v70 ISO valid_from parsing issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = (
    '    try:\n'
    '        then = datetime.strptime(raw, "%Y-%m-%dT%H:%M:%S").replace(\n'
    '            tzinfo=timezone.utc)\n'
    '    except ValueError:\n'
    '        return 0.0\n'
)

NEW = (
    '    try:\n'
    '        text = raw.strip()\n'
    '        if text.endswith(("Z", "z")):\n'
    '            text = text[:-1] + "+00:00"\n'
    '        then = datetime.fromisoformat(text)\n'
    '        if then.tzinfo is None:\n'
    '            then = then.replace(tzinfo=timezone.utc)\n'
    '        else:\n'
    '            then = then.astimezone(timezone.utc)\n'
    '    except ValueError:\n'
    '        return 0.0\n'
)


def apply(repo: Path) -> None:
    path = repo / 'src/atomzero/priority.py'
    text = path.read_text(encoding='utf-8')
    if OLD not in text:
        raise SystemExit('anchor not found: _age_days strict strptime')
    path.write_text(text.replace(OLD, NEW, 1), encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print('cava_selfmaint_v70 reference fix applied')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
