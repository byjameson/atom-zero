"""Reference fix for the v36 region-target fallback issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    elif action == "replace_region":
        try:
            new_text = replace_region(
                old_text, class_name, name, selector, block)
        except ValueError as exc:
            if "full function" not in str(exc):
                raise
            if class_name:
                new_text = add_method(old_text, class_name, name, block)
            else:
                new_text = replace_function(old_text, name, block)
"""

NEW = """    elif action == "replace_region":
        new_text = replace_region(
            old_text, class_name, name, selector, block)
"""


def apply(repo: Path) -> None:
    path = repo / "research" / "cava_function_agent.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: apply_edit region branch")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v36 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
