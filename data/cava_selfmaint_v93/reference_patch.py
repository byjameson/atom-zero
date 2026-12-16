"""Reference fix for prepared copy_tool quoted-bracket scan."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = r'''    while index < length:
        if text[index] != "[":
            index += 1
            continue
        start = index + 1
        cursor = start
        quote: str | None = None
        escaped = False
        while cursor < length:
            char = text[cursor]
            if quote is not None:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == quote:
                    quote = None
                cursor += 1
                continue
            if char in "\"'" and _opens_quote(text, cursor, start):
                quote = char
            elif char == "[":
                raise ValueError("nested '[' is not supported")
            elif char == "]":
                break
            cursor += 1
        if cursor >= length:
            raise ValueError("unclosed '[' in input")
        blocks.append(text[start:cursor])
        index = cursor + 1
'''

NEW = r'''    quote: str | None = None
    escaped = False
    while index < length:
        char = text[index]
        if quote is not None:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            index += 1
            continue
        if char in "\"'" and _opens_quote(text, index):
            quote = char
            index += 1
            continue
        if char != "[":
            index += 1
            continue
        start = index + 1
        cursor = start
        quote = None
        escaped = False
        while cursor < length:
            char = text[cursor]
            if quote is not None:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == quote:
                    quote = None
                cursor += 1
                continue
            if char in "\"'" and _opens_quote(text, cursor, start):
                quote = char
            elif char == "[":
                raise ValueError("nested '[' is not supported")
            elif char == "]":
                break
            cursor += 1
        if cursor >= length:
            raise ValueError("unclosed '[' in input")
        blocks.append(text[start:cursor])
        index = cursor + 1
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/copy_tool.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit(
            "anchor not found: _bracket_blocks outer scan loop")
    if text.count(OLD) != 1:
        raise SystemExit(
            "anchor not unique: _bracket_blocks outer scan loop")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("copy_tool_quoted_bracket_blocks reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
