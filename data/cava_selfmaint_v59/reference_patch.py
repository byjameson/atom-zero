"""Reference fix for the cava_selfmaint_v59 save-failure issue."""
from __future__ import annotations

import argparse
from pathlib import Path

PAIRS = [('            item["status"] = status\n            item["resolved_at"] = _now()\n            item.update({key: value for key, value in fields.items()\n                         if value is not None})\n            self._save()\n            return copy.deepcopy(item)\n', '            item["status"] = status\n            item["resolved_at"] = _now()\n            item.update({key: value for key, value in fields.items()\n                         if value is not None})\n            try:\n                self._save()\n            except Exception:\n                self._reload()\n                raise\n            return copy.deepcopy(item)\n')]


def apply(repo: Path) -> None:
    path = repo / 'src/atomzero/knowledge_gaps.py'
    text = path.read_text(encoding="utf-8")
    for old, new in PAIRS:
        if old not in text:
            raise SystemExit("anchor not found: KnowledgeGapStore._resolve")
        text = text.replace(old, new, 1)
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("cava_selfmaint_v59 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
