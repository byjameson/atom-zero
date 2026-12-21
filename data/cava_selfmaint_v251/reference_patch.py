"""Reference fix for version_diff.split_blocks unicode line separators.

Target: src/atomzero/version_diff.py:split_blocks
(line 38 at HEAD 04a757f3).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''            _SPACE_RE.sub(" ", line).strip() for line in raw.splitlines()
'''

NEW_BLOCK = r'''            _SPACE_RE.sub(" ", line).strip() for line in raw.split("\n")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/version_diff.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: version_diff splitlines")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: version_diff splitlines")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("version_diff split_blocks newline-only fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
