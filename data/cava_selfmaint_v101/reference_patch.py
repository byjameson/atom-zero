"""Reference fix for prepared doc_memory citation provenance refresh."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = (
    '    source = sources.get(key)\n'
    '    if source is None:\n'
    '        source = {"source": hit.get("source", ""),\n'
    '                  "title": hit.get("title", "")}\n'
    '        for field in ("kind", "source_url", "teacher", "model", "verified",\n'
    '                      "reviewer", "verified_at"):\n'
    '            if field in hit:\n'
    '                source[field] = hit[field]\n'
    '        sources[key] = source\n'
)

NEW = (
    '    source = sources.get(key)\n'
    '    if source is None:\n'
    '        source = {"source": hit.get("source", ""),\n'
    '                  "title": hit.get("title", "")}\n'
    '        sources[key] = source\n'
    '    for field in ("kind", "source_url", "teacher", "model", "verified",\n'
    '                  "reviewer", "verified_at"):\n'
    '        if field in hit:\n'
    '            source[field] = hit[field]\n'
)


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/doc_memory.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit(
            "anchor not found: add_citation_source provenance branch")
    if text.count(OLD) != 1:
        raise SystemExit(
            "anchor not unique: add_citation_source provenance branch")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("doc_memory_citation_provenance_refresh reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
