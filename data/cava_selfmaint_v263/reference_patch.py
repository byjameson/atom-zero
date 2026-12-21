"""Reference fix for adapter_candidates._load_examples Unicode splitting.

Target: src/atomzero/adapter_candidates.py:_load_examples
(lines 590:606 at base; bug line 596).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    for number, line in enumerate(raw.splitlines(), start=1):
        if not line.strip():
'''

NEW_BLOCK = '''    for number, line in enumerate(raw.split("\\n"), start=1):
        if not line.strip():
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/adapter_candidates.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: adapter_candidates _load_examples loop")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit(
            "anchor not unique: adapter_candidates _load_examples loop")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("adapter_candidates _load_examples newline split fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
