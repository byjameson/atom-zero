"""Reference fix for copy_tool._normalize_pairs missing key/value handling.

Target: src/atomzero/copy_tool.py:_normalize_pairs lines 340:361.
The function stringified raw_key and raw_value before validating them, so None
was converted to the literal text "None" and passed the key/value checks.
Reject None explicitly as a missing key or missing value before conversion.
Non-None scalars keep their existing stringification behavior.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''        raw_key, raw_value = pair
        key = str(raw_key).strip()
        value = raw_value if isinstance(raw_value, str) else str(raw_value)
'''

NEW_BLOCK = r'''        raw_key, raw_value = pair
        if raw_key is None:
            raise ValueError(f"pair {index}: missing key")
        if raw_value is None:
            raise ValueError(f"pair {index}: missing value")
        key = str(raw_key).strip()
        value = raw_value if isinstance(raw_value, str) else str(raw_value)
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/copy_tool.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: copy_tool._normalize_pairs count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("copy_tool._normalize_pairs None key/value fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
