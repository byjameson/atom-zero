"""Reference fix for cava_selfmaint_v76 stale-running ISO started_at parsing."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = (
    '                    started = time.mktime(time.strptime(\n'
    '                        str(item.get("started_at", "")),\n'
    '                        "%Y-%m-%dT%H:%M:%S"))\n'
)

NEW = (
    '                    from datetime import datetime\n'
    '                    raw_started = str(item.get("started_at", "")).strip()\n'
    '                    if raw_started.endswith(("Z", "z")):\n'
    '                        raw_started = raw_started[:-1] + "+00:00"\n'
    '                    started = datetime.fromisoformat(raw_started).timestamp()\n'
)


def apply(repo: Path) -> None:
    path = repo / 'src/atomzero/research_queue.py'
    text = path.read_text(encoding='utf-8')
    if OLD not in text:
        raise SystemExit('anchor not found: recover_stale_running started_at')
    path.write_text(text.replace(OLD, NEW, 1), encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print('cava_selfmaint_v76 reference fix applied')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
