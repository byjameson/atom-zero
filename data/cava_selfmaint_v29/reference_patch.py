"""Reference fix for the v29 weekly-report verify nested-copy issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '''                if status == "ok":
                    counts["ok"] += 1
                item = dict(entry)
'''

NEW = '''                if status == "ok":
                    counts["ok"] += 1
                item = json.loads(json.dumps(entry))
'''


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "weekly_reports.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: verify item copy")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v29 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
