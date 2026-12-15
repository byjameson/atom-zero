"""Reference fix for the v26 link_evidence nested-list aliasing issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '        item = dict(claim) if isinstance(claim, dict) else {"text": text}\n'

NEW = '''        item = (json.loads(json.dumps(claim))
                if isinstance(claim, dict) else {"text": text})
'''


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "claims.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: link_evidence item copy")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v26 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
