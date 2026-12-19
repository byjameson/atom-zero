"""Reference fix for the defect-scan group(1) guard."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """        if highest < 2:
            continue
"""

NEW = """        if highest < 1:
            continue
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/defect_scan.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: group-read guard")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: group-read guard")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("defect_scan_group1_reads reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
