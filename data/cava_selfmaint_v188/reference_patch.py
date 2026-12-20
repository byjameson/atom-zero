"""Reference fix B: when a newly ingested file is a cross-source duplicate,
remove any stale indexed copy previously stored under that source name.

Target: src/atomzero/doc_memory.py:DocMemory.add_file_result
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '''        if dedupe_across_sources:
            duplicates = self.find_by_content_sha(
                content_sha, exclude_source=indexed_source)
            if duplicates:
                return {
'''

NEW = '''        if dedupe_across_sources:
            duplicates = self.find_by_content_sha(
                content_sha, exclude_source=indexed_source)
            if duplicates:
                try:
                    self.forget(indexed_source)
                except SourceNotFound:
                    pass
                return {
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/doc_memory.py"
    text = path.read_text(encoding="utf-8")
    if text.count(OLD) != 1:
        raise SystemExit(
            f"anchor not unique ({text.count(OLD)} matches): add_file_result "
            "dedupe branch")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("doc_memory add_file_result stale-duplicate fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
