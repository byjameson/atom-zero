"""Reference fix for prepared evaluation archive nested forbidden keys."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """        forbidden = sorted(set(entry) & FORBIDDEN_ARCHIVE_KEYS)
"""

NEW = """        forbidden = []
        stack = [(entry, "")]
        while stack:
            value, prefix = stack.pop()
            if isinstance(value, dict):
                for key, item in reversed(list(value.items())):
                    name = str(key)
                    path = f"{prefix}.{name}" if prefix else name
                    if name in FORBIDDEN_ARCHIVE_KEYS:
                        forbidden.append(path)
                    stack.append((item, path))
            elif isinstance(value, (list, tuple)):
                for index in range(len(value) - 1, -1, -1):
                    stack.append((value[index], f"{prefix}[{index}]"))
        forbidden = sorted(forbidden)
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/evaluation.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit(
            "anchor not found: verify_archive forbidden-key assignment")
    if text.count(OLD) != 1:
        raise SystemExit(
            "anchor not unique: verify_archive forbidden-key assignment")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("evaluation_archive_nested_forbidden_keys reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
