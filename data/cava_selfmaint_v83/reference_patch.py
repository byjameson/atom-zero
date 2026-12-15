"""Reference fix for prepared aisc_spec _default_generated_on local date."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '            return date.fromisoformat(candidate).isoformat()\n'

NEW = (
    '            from datetime import datetime\n'
    '            text = created.strip()\n'
    '            candidate = (\n'
    '                text[:-1] + "+00:00"\n'
    '                if text.endswith(("Z", "z"))\n'
    '                else text\n'
    '            )\n'
    '            try:\n'
    '                parsed = datetime.fromisoformat(candidate)\n'
    '            except ValueError:\n'
    '                return date.fromisoformat(created.strip()[:10]).isoformat()\n'
    '            if parsed.tzinfo is not None:\n'
    '                parsed = parsed.astimezone()\n'
    '            return parsed.date().isoformat()\n'
)


def apply(repo: Path) -> None:
    path = repo / 'src/atomzero/aisc_spec.py'
    text = path.read_text(encoding='utf-8')
    if OLD not in text:
        raise SystemExit('anchor not found: _default_generated_on created date')
    path.write_text(text.replace(OLD, NEW, 1), encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print('aisc_default_generated_on_local_date reference fix applied')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
