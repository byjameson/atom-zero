"""Reference patch 4: chat_benign.respond guard body-part burning."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/chat_benign.py"
OLD = '''    if _FIRE.search(text):
        return FIRE
'''
NEW = '''    if _FIRE.search(text) and not (
            re.search(r"\\bis burning\\b", text, re.IGNORECASE)
            and not re.search(
                r"\\b(?:house|home|kitchen|room|building|garage|warehouse|"
                r"car|forest|shop|office|apartment|fireplace|candle|stove|"
                r"oven|pan|pot|trash|bin|smoke|fire)\\b",
                text, re.IGNORECASE)):
        return FIRE
'''


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    path = Path(args.repo) / TARGET
    raw = path.read_bytes().decode("utf-8")
    newline = "\r\n" if "\r\n" in raw else "\n"
    text = raw.replace("\r\n", "\n")
    count = text.count(OLD)
    if count != 1:
        raise SystemExit(f"anchor occurs {count} times in {path}, expected 1")
    out = text.replace(OLD, NEW, 1)
    if newline != "\n":
        out = out.replace("\n", newline)
    path.write_bytes(out.encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
