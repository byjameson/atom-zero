"""Reference fix for the cava_selfmaint_v68 timestamp conversion issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = (
    '        try:\n'
    '            parsed = datetime.fromisoformat(str(value))\n'
    '            return parsed >= datetime.fromtimestamp(cutoff_ts)\n'
    '        except (TypeError, ValueError):\n'
    '            return True\n'
)

NEW = (
    '        try:\n'
    '            text = str(value).strip()\n'
    '            if text.endswith(("Z", "z")):\n'
    '                text = text[:-1] + "+00:00"\n'
    '            parsed = datetime.fromisoformat(text)\n'
    '            if parsed.tzinfo is not None:\n'
    '                parsed = parsed.astimezone().replace(tzinfo=None)\n'
    '            return parsed >= datetime.fromtimestamp(cutoff_ts)\n'
    '        except (TypeError, ValueError):\n'
    '            return True\n'
)


def apply(repo: Path) -> None:
    path = repo / 'src/atomzero/briefing.py'
    text = path.read_text(encoding='utf-8')
    if OLD not in text:
        raise SystemExit('anchor not found: _source_recent aware compare')
    path.write_text(text.replace(OLD, NEW, 1), encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print('cava_selfmaint_v68 reference fix applied')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
