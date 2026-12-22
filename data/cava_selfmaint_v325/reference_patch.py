"""Reference fix for proactive._parse_datetime out-of-range offsets.

Target: src/atomzero/proactive.py:_parse_datetime lines 103:107.
_parse_datetime caught only ValueError around _as_local(datetime.fromisoformat
(candidate)). Converting a timezone-aware ISO timestamp near year 0001 or 9999
can raise OverflowError/OSError in astimezone(), which leaked instead of
returning None like every other invalid input path.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    candidate = text[:-1] + "+00:00" if text.endswith(("Z", "z")) else text
    try:
        return _as_local(datetime.fromisoformat(candidate))
    except ValueError:
        pass
'''

NEW_BLOCK = r'''    candidate = text[:-1] + "+00:00" if text.endswith(("Z", "z")) else text
    try:
        return _as_local(datetime.fromisoformat(candidate))
    except (ValueError, OSError, OverflowError):
        pass
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/proactive.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: proactive._parse_datetime count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("proactive._parse_datetime overflow fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
