"""Reference fix for version_diff.main non-UTF-8 input handling.

Target: src/atomzero/version_diff.py:main (base lines 141-146).
Catch UnicodeDecodeError alongside OSError when reading the two input files so
the CLI prints an input error and returns 2 instead of leaking a traceback.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    try:
        old_text = _read(args.old)
        new_text = _read(args.new)
    except OSError as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
'''

NEW_BLOCK = '''    try:
        old_text = _read(args.old)
        new_text = _read(args.new)
    except (OSError, UnicodeDecodeError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/version_diff.py"
    text = path.read_text(encoding="utf-8-sig")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit(
            f"anchor not unique: version_diff.main count="
            f"{text.count(OLD_BLOCK)}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("version_diff.main non-UTF-8 input fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
