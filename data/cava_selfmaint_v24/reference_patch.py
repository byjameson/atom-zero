"""Reference fix for the v24 weekly-report list shallow-copy issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '''                if tag != "all" and entry_tag != tag:
                    continue
                item = dict(entry)
                raw = str(item.get("path", "") or "")
'''

NEW = '''                if tag != "all" and entry_tag != tag:
                    continue
                item = json.loads(json.dumps(entry))
                raw = str(item.get("path", "") or "")
'''


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "weekly_reports.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: list item copy")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v24 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
