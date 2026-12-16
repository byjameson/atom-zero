"""Reference fix for prepared skills chain previous-placeholder repair."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = r"""        if index and carry_context and not uses_previous:
            if "{previous}" in step_query:
                step_query = step_query.replace("{previous}", previous)
            else:
                step_query += (
                    f"\n\nPrevious step ({results[-1]['skill']}) output:\n"
                    f"{previous}")
        elif "{previous}" in step_query:
            step_query = step_query.replace("{previous}", "")
"""

NEW = r"""        if index and carry_context:
            if "{previous}" in step_query:
                step_query = step_query.replace("{previous}", previous)
            elif not uses_previous:
                step_query += (
                    f"\n\nPrevious step ({results[-1]['skill']}) output:\n"
                    f"{previous}")
        elif "{previous}" in step_query:
            step_query = step_query.replace("{previous}", "")
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/skills.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit(
            "anchor not found: execute_chain previous-query block")
    if text.count(OLD) != 1:
        raise SystemExit(
            "anchor not unique: execute_chain previous-query block")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("skills_chain_previous_placeholder reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
