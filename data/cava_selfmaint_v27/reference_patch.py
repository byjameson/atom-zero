"""Reference fix for the v27 CitationGate filter nested-aliasing issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '            item = dict(hit)\n'

NEW = '            item = json.loads(json.dumps(hit))\n'


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "citation_gate.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: filter item copy")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v27 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
