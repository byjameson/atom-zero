"""Reference fix for prepared aisc_coverage evidence-path normalization."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """        normalized = match.replace("\\\\", "/").lstrip("./")
"""

NEW = """        normalized = match.replace("\\\\", "/")
        while normalized.startswith("./"):
            normalized = normalized[2:]
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/aisc_coverage.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit(
            "anchor not found: evidence_files normalization assignment")
    if text.count(OLD) != 1:
        raise SystemExit(
            "anchor not unique: evidence_files normalization assignment")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("aisc_coverage_evidence_paths reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
