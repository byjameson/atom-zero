"""Reference fix for the self_code bare clock-call crash."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """                owner = func.value
"""

NEW = """                owner = (func.value if isinstance(func, ast.Attribute)
                         else None)
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/self_code.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: wall-clock owner lookup")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: wall-clock owner lookup")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("self_code_bare_clock_call_crash reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
