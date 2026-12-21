"""Reference fix for ExpertManifest.validate hash newline acceptance.

Target: src/atomzero/experts.py:ExpertManifest.validate
(lines 82:85 at HEAD 430cf257; bug line 84).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''            if not isinstance(value, str) or not HEX64_RE.match(value.lower()):
'''

NEW_BLOCK = '''            if not isinstance(value, str) or not HEX64_RE.fullmatch(value.lower()):
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/experts.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: experts hash match")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: experts hash match")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("experts validate hash fullmatch fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
