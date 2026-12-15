"""Reference fix for cava_selfmaint_v74 rank_tasks valid_from order."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_HELPER_ANCHOR = (
    'def rank_tasks(records: list[dict], *,\n'
)

NEW_HELPER = (
    'def _valid_from_sort_key(row: dict) -> tuple[int, float]:\n'
    '    raw = str(row.get("valid_from") or "").strip()\n'
    '    if not raw:\n'
    '        return (0, 0.0)\n'
    '    text = raw[:-1] + "+00:00" if raw.endswith(("Z", "z")) else raw\n'
    '    try:\n'
    '        moment = datetime.fromisoformat(text)\n'
    '    except ValueError:\n'
    '        return (0, 0.0)\n'
    '    if moment.tzinfo is None:\n'
    '        moment = moment.replace(tzinfo=timezone.utc)\n'
    '    return (1, moment.timestamp())\n'
    '\n'
    '\n'
    'def rank_tasks(records: list[dict], *,\n'
)

OLD = (
    '    scored.sort(key=lambda row: (\n'
    '        -row["score"], str(row.get("valid_from") or ""), str(row.get("id") or "")))\n'
)

NEW = (
    '    scored.sort(key=lambda row: (\n'
    '        -row["score"], _valid_from_sort_key(row), str(row.get("id") or "")))\n'
)


def apply(repo: Path) -> None:
    path = repo / 'src/atomzero/priority.py'
    text = path.read_text(encoding='utf-8')
    if OLD_HELPER_ANCHOR not in text:
        raise SystemExit('anchor not found: rank_tasks definition')
    if OLD not in text:
        raise SystemExit('anchor not found: rank_tasks sort key')
    text = text.replace(OLD_HELPER_ANCHOR, NEW_HELPER, 1)
    text = text.replace(OLD, NEW, 1)
    path.write_text(text, encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print('cava_selfmaint_v74 reference fix applied')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
