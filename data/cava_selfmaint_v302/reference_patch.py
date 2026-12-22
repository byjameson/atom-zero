"""Reference fix for copy_tool._decode_value malformed quoted values.

Target: src/atomzero/copy_tool.py:_decode_value lines 193:197.
A quoted value must close at the matching unescaped quote and end the value.
Reject unescaped interior quotes and trailing characters after the closing
quote with ValueError instead of silently folding them into the value.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    if value[0] in "\\"'":
        if len(value) < 2 or value[-1] != value[0]:
            raise ValueError(
                f"pair {index}: unterminated quoted value {_preview(value)!r}")
        return _unescape(value[1:-1], value[0])
'''

NEW_BLOCK = '''    if value[0] in "\\"'":
        quote = value[0]
        escaped = False
        closing = -1
        for position in range(1, len(value)):
            char = value[position]
            if escaped:
                escaped = False
            elif char == "\\\\":
                escaped = True
            elif char == quote:
                closing = position
                break
        if closing < 0 or closing != len(value) - 1:
            raise ValueError(
                f"pair {index}: unterminated quoted value {_preview(value)!r}")
        return _unescape(value[1:-1], quote)
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/copy_tool.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: copy_tool._decode_value count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("copy_tool._decode_value quoted value fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
