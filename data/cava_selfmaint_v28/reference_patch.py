"""Reference fix for the v28 compare shallow-copy issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '''        left = self.get(left_id)
        right = self.get(right_id)
'''

NEW = '''        left = json.loads(json.dumps(self.get(left_id)))
        right = json.loads(json.dumps(self.get(right_id)))
'''


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "weekly_reports.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: compare left/right copies")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v28 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
