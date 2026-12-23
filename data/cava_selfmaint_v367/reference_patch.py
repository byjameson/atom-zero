"""Reference patch 4: validate teacher_notes source_url authority."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/teacher_notes.py"
OLD = '''        parsed = urllib.parse.urlparse(source_url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise ValueError("source_url must be an http(s) URL")
'''
NEW = '''        parsed = urllib.parse.urlparse(source_url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise ValueError("source_url must be an http(s) URL")
        try:
            parsed.port
        except ValueError as exc:
            raise ValueError(
                "source_url must be an http(s) URL") from exc
        if any(ch.isspace() for ch in parsed.netloc):
            raise ValueError("source_url must be an http(s) URL")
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
    print(f"patched {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
