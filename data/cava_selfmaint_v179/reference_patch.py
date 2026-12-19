"""Reference fix for per-source max_claims in compare_sources."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BODY = '''    left_claims = extract_claims(docs, source)
    if against:
        right_claims = extract_claims(docs, against)
        candidate_sources = [against]
    else:
        candidate_sources = sorted({
            item.get("source", "") for item in docs.chunks(5000)
            if item.get("source") and item.get("source") != source})
        right_claims = []
        for candidate in candidate_sources:
            try:
                right_claims.extend(extract_claims(docs, candidate))
            except ValueError:
                continue
    left_claims = left_claims[:max_claims]
    right_claims = right_claims[:max_claims]
'''

NEW_BODY = '''    left_claims = extract_claims(docs, source)
    if against:
        right_claims = extract_claims(docs, against)[:max_claims]
        candidate_sources = [against]
    else:
        candidate_sources = sorted({
            item.get("source", "") for item in docs.chunks(5000)
            if item.get("source") and item.get("source") != source})
        right_claims = []
        for candidate in candidate_sources:
            try:
                right_claims.extend(
                    extract_claims(docs, candidate)[:max_claims])
            except ValueError:
                continue
    left_claims = left_claims[:max_claims]
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/contradictions.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BODY not in text:
        raise SystemExit("anchor not found: compare_sources body")
    if text.count(OLD_BODY) != 1:
        raise SystemExit("anchor not unique: compare_sources body")
    path.write_text(text.replace(OLD_BODY, NEW_BODY, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("contradictions_all_sources_max_claims reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
