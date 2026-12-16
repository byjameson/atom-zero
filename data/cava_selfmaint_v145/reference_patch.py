"""Reference fix for the consensus CLI leaking UnicodeDecodeError."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    try:
        if args.file:
            payload = json.loads(args.file.read_text(encoding="utf-8-sig"))
        else:
            raw = sys.stdin.read()
            payload = json.loads(raw) if raw.strip() else []
    except (OSError, json.JSONDecodeError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
"""

NEW = """    try:
        if args.file:
            payload = json.loads(args.file.read_text(encoding="utf-8-sig"))
        else:
            raw = sys.stdin.read()
            payload = json.loads(raw) if raw.strip() else []
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/consensus.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: consensus input read")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: consensus input read")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("consensus_cli_file_non_utf8 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
