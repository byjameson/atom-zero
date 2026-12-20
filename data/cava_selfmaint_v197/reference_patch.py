"""Reference fix: find_by_content_sha must validate a 64-character hex digest.

Target: src/atomzero/doc_memory.py:DocMemory.find_by_content_sha
Selector: src/atomzero/doc_memory.py:DocMemory.find_by_content_sha:lines:1240:1242
(1-based inclusive lines on current HEAD d021c4ce / 7e307f08 / 46cf0922)

The method docstring/error message promise a 64-character hex digest, but the
implementation only checked ``len(sha) != 64``.  Any 64-character non-hex
string (for example ``"g" * 64``) was accepted and silently returned ``[]``.
Also normalize uppercase hex to the lowercase form stored in ``docs.sha`` so a
valid hex digest works regardless of case.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''        sha = str(sha or "").strip()
        if len(sha) != 64:
            raise ValueError("sha must be a 64-character hex digest")
'''

NEW_BLOCK = '''        sha = str(sha or "").strip().lower()
        if len(sha) != 64 or any(
                ch not in "0123456789abcdef" for ch in sha):
            raise ValueError("sha must be a 64-character hex digest")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/doc_memory.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: find_by_content_sha digest check")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: find_by_content_sha digest check")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("doc_memory find_by_content_sha hex validation reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
