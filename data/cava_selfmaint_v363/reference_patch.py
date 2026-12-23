"""Reference patch 4: decode growth_report._load_json files strictly."""
from __future__ import annotations

import argparse
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()

    path = Path(args.repo) / "src" / "atomzero" / "growth_report.py"
    text = path.read_bytes().decode("utf-8")
    old = "\r\n".join([
        "def _load_json(path: str) -> dict:",
        '    if path == "-":',
        '        raw = sys.stdin.read().lstrip("\\ufeff")',
        "    else:",
        "        raw = Path(path).expanduser().read_text(",
        '            encoding="utf-8-sig", errors="replace")',
    ])
    new = "\r\n".join([
        "def _load_json(path: str) -> dict:",
        '    if path == "-":',
        '        raw = sys.stdin.read().lstrip("\\ufeff")',
        "    else:",
        "        raw = Path(path).expanduser().read_text(",
        '            encoding="utf-8-sig")',
    ])
    assert text.count(old) == 1, f"anchor count {text.count(old)}"
    path.write_bytes(text.replace(old, new, 1).encode("utf-8"))
    print(f"patched {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
