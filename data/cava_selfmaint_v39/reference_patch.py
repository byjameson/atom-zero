"""Reference fix for the v39 keep_preview shallow-copy issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = "            return [dict(item) for item in removed]\n"
NEW = "            return [json.loads(json.dumps(item)) for item in removed]\n"


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "weekly_reports.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: keep_preview return")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v39 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
