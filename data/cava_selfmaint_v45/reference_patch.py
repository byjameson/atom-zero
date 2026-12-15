"""Reference fix for the v45 JobReceipt.from_dict aliasing issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '''        values = {key: value for key, value in payload.items()
                  if key in allowed}
'''

NEW = '''        values = {key: json.loads(json.dumps(value))
                  for key, value in payload.items() if key in allowed}
'''


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "jobs.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: JobReceipt.from_dict values")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v45 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
