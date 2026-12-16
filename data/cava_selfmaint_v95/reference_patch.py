"""Reference fix for prepared timeline provenance dedup key."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = (
    '        key = (event["source"], event["date"], event["text"])\n'
)

NEW = r'''        key = (
            event["source"], event["date"], event["text"],
            event["page"], event["section"],
        )
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/timeline.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit(
            "anchor not found: extract_timeline dedup key")
    if text.count(OLD) != 1:
        raise SystemExit(
            "anchor not unique: extract_timeline dedup key")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("timeline_dedup_provenance_key reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
