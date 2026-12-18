"""Reference fix for the citation gate crashing on non-JSON metadata."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """            item = json.loads(json.dumps(hit))
"""

NEW = """            import copy

            item = copy.deepcopy(hit)
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/citation_gate.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: hit clone")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: hit clone")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("citation_gate_metadata_copy reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
