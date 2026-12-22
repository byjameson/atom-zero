"""Reference fix for lora._adapter_int non-finite value overflow.

Target: src/atomzero/lora.py:_adapter_int (lines 587-597 at HEAD 188882e9).
int(float('inf')) raises OverflowError, which escapes the integer validator
instead of raising AdapterMergeError. Catch OverflowError with the other
conversion errors.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    try:
        number = int(value)
    except (TypeError, ValueError) as exc:
        raise AdapterMergeError(
            f"{label} must be an integer, got {value!r}") from exc
'''

NEW_BLOCK = '''    try:
        number = int(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise AdapterMergeError(
            f"{label} must be an integer, got {value!r}") from exc
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/lora.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: _adapter_int conversion")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: _adapter_int conversion")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("lora _adapter_int non-finite conversion fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
