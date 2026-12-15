"""Reference fix for prepared ConversationMemory._hybrid_rerank valid_from order."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '        scored.sort(key=lambda item: (-item[0], str(item[1]["valid_from"])))\n'
ANCHOR = (
    '            scored.append((0.5 * cosine + 0.5 * overlap, row))\n'
    '        scored.sort(key=lambda item: (-item[0], str(item[1]["valid_from"])))\n'
)

NEW = (
    '        from datetime import datetime, timezone\n'
    '        ranked = []\n'
    '        for item in scored:\n'
    '            try:\n'
    '                raw = str(item[1]["valid_from"] or "").strip()\n'
    '            except (KeyError, IndexError, TypeError):\n'
    '                raw = ""\n'
    '            normalized = (\n'
    '                raw[:-1] + "+00:00"\n'
    '                if raw.endswith(("Z", "z"))\n'
    '                else raw\n'
    '            )\n'
    '            try:\n'
    '                moment = datetime.fromisoformat(normalized)\n'
    '            except ValueError:\n'
    '                stamp = float("-inf")\n'
    '            else:\n'
    '                if moment.tzinfo is None:\n'
    '                    moment = moment.replace(tzinfo=timezone.utc)\n'
    '                stamp = moment.timestamp()\n'
    '            ranked.append((item[0], stamp, item[1]))\n'
    '        scored = [\n'
    '            (score, row) for score, _, row in sorted(\n'
    '                ranked, key=lambda entry: (-entry[0], entry[1]))]\n'
)


def apply(repo: Path) -> None:
    path = repo / 'src/atomzero/conversation_memory.py'
    text = path.read_text(encoding='utf-8')
    if ANCHOR not in text:
        raise SystemExit(
            'anchor not found: ConversationMemory._hybrid_rerank sort')
    replacement = (
        '            scored.append((0.5 * cosine + 0.5 * overlap, row))\n'
        + NEW
    )
    path.write_text(text.replace(ANCHOR, replacement, 1), encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print('conversation_memory_hybrid_rerank_instant_order reference fix applied')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
