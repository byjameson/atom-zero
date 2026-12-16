"""Reference fix for the claims CLI leaking UnicodeDecodeError."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """        try:
            text = Path(args.file).read_text(encoding="utf-8-sig")
        except OSError as exc:
            print(f"cannot read file: {exc}", file=sys.stderr)
            return 2
"""

NEW = """        try:
            text = Path(args.file).read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as exc:
            print(f"cannot read file: {exc}", file=sys.stderr)
            return 2
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/claims.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: claims file read")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: claims file read")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("claims_cli_file_non_utf8 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
