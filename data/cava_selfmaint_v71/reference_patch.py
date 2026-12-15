"""Reference fix for cava_selfmaint_v71 aware now promotion stamp."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = (
    '    stamp = (now.strftime("%Y-%m-%dT%H:%M:%SZ")\n'
    '             if hasattr(now, "strftime")\n'
    '             else str(now or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))\n'
)

NEW = (
    '    from datetime import timezone as _timezone\n'
    '    if hasattr(now, "strftime"):\n'
    '        moment = now\n'
    '        if getattr(moment, "tzinfo", None) is not None:\n'
    '            moment = moment.astimezone(_timezone.utc)\n'
    '        stamp = moment.strftime("%Y-%m-%dT%H:%M:%SZ")\n'
    '    else:\n'
    '        stamp = str(now or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))\n'
)


def apply(repo: Path) -> None:
    path = repo / 'src/atomzero/adapter_candidates.py'
    text = path.read_text(encoding='utf-8')
    if OLD not in text:
        raise SystemExit('anchor not found: promote_candidate stamp')
    path.write_text(text.replace(OLD, NEW, 1), encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print('cava_selfmaint_v71 reference fix applied')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
