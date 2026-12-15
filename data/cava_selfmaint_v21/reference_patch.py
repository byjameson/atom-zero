"""Reference fix for the v21 daily-brief datetime stamp issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '    stamp = (now or time.strftime("%Y-%m-%d %H:%M"))\n'

NEW = '''    stamp = (now.strftime("%Y-%m-%d %H:%M")
             if isinstance(now, datetime)
             else str(now or time.strftime("%Y-%m-%d %H:%M")))
'''


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "briefing.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: build_briefing stamp")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v21 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
