"""Reference fix for the v48 ResearchQueue.add save-failure issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '''            self.items.append(item)
            self._save()
            return copy.deepcopy(item)
'''

NEW = '''            self.items.append(item)
            try:
                self._save()
            except Exception:
                self._reload()
                raise
            return copy.deepcopy(item)
'''


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "research_queue.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: ResearchQueue.add save block")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v48 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
