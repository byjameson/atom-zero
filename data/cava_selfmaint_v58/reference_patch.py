"""Reference fix for the cava_selfmaint_v58 save-failure issue."""
from __future__ import annotations

import argparse
from pathlib import Path

PAIRS = [('                    item["count"] = int(item.get("count", 1)) + 1\n                    item["last_seen"] = _now()\n                    if session_id:\n                        item["session_id"] = session_id\n                    self._save()\n                    return copy.deepcopy(item)\n', '                    item["count"] = int(item.get("count", 1)) + 1\n                    item["last_seen"] = _now()\n                    if session_id:\n                        item["session_id"] = session_id\n                    try:\n                        self._save()\n                    except Exception:\n                        self._reload()\n                        raise\n                    return copy.deepcopy(item)\n'), ('            self.items.append(item)\n            self._save()\n            return copy.deepcopy(item)\n', '            self.items.append(item)\n            try:\n                self._save()\n            except Exception:\n                self._reload()\n                raise\n            return copy.deepcopy(item)\n')]


def apply(repo: Path) -> None:
    path = repo / 'src/atomzero/knowledge_gaps.py'
    text = path.read_text(encoding="utf-8")
    for old, new in PAIRS:
        if old not in text:
            raise SystemExit("anchor not found: KnowledgeGapStore.add")
        text = text.replace(old, new, 1)
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("cava_selfmaint_v58 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
