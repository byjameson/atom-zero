"""Reference fix for the v30 weekly-report repair nested-copy issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '''                counts[status] += 1
                item = dict(entry)
'''

NEW = '''                counts[status] += 1
                item = json.loads(json.dumps(entry))
'''


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "weekly_reports.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: repair item copy")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v30 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
