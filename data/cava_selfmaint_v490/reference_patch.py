"""Reference patch 3: web_research._Text.handle_data skip check before title."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/web_research.py"
OLD = (
    '    def handle_data(self, data):\n'
    '        if self._in_title:\n'
    '            self.title += data\n'
    '        elif not self._skip:\n'
    '            text = re.sub(r"\\s+", " ", data).strip()\n'
    '            if text:\n'
    '                self.parts.append(text)\n'
)
NEW = (
    '    def handle_data(self, data):\n'
    '        if self._skip:\n'
    '            return\n'
    '        if self._in_title:\n'
    '            self.title += data\n'
    '        else:\n'
    '            text = re.sub(r"\\s+", " ", data).strip()\n'
    '            if text:\n'
    '                self.parts.append(text)\n'
)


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
    applied = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
    if applied.count(NEW) != 1 or applied == text:
        raise SystemExit(f"verification failed for {path}")
    print(f"patched {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
