"""Reference fix for abbreviated-month sentence splitting."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    return [part.strip() for part in
            re.split(r"(?<=[.!?])\\s+|\\n+", str(text or ""))
            if part.strip()]
"""

NEW = """    return [part.strip() for part in
            re.split(r"(?<=[.!?])\\s+(?![0-9])|\\n+", str(text or ""))
            if part.strip()]
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/timeline.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: sentence split")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: sentence split")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("timeline_abbreviated_month reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
