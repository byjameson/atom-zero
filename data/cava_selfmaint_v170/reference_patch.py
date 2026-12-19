"""Reference fix for the global relation cap crowding out one relation type."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '''    relations = data.get("relations", [])\n'''

NEW = '''    relations = []
    for name in sorted(RELATION_NAMES):
        part = extract_relations(docs, relation=name, limit=5000)
        relations.extend(part.get("relations", []))
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/relations.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: relation path input")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: relation path input")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("relations_path_per_type reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
