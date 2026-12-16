"""Reference fix for prepared consensus claim cluster compatibility."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """            if score >= min_overlap and score > best and _compatible(
                    row["text"], representative):
                match = cluster
                best = score
"""

NEW = """            if score >= min_overlap and score > best and all(
                    _compatible(row["text"], claim["text"])
                    for claim in cluster["claims"]):
                match = cluster
                best = score
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/consensus.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit(
            "anchor not found: cluster_claims membership if")
    if text.count(OLD) != 1:
        raise SystemExit(
            "anchor not unique: cluster_claims membership if")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("consensus_cluster_all_claim_numbers reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
