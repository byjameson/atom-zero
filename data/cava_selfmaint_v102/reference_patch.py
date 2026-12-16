"""Reference fix for prepared instruction_verifier repository-root repair."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = (
    '    args = parser.parse_args(argv)\n'
    '\n'
    '    report = {}\n'
)

NEW = (
    '    args = parser.parse_args(argv)\n'
    '\n'
    '    ROOT = Path(__file__).resolve().parents[2]\n'
    '    report = {}\n'
)


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/instruction_verifier.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit(
            "anchor not found: main report initialization")
    if text.count(OLD) != 1:
        raise SystemExit(
            "anchor not unique: main report initialization")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("instruction_verifier_main_repo_root reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
