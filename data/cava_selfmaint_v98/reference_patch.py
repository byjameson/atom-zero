"""Reference fix for prepared self_code_diff missing line default."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = (
    'def _simple(finding: dict) -> dict:\n'
    '    return {field: finding.get(field) for field in _FIELDS}\n'
)

NEW = (
    'def _simple(finding: dict) -> dict:\n'
    '    return {field: (finding.get(field, 0) if field == "line"\n'
    '                    else finding.get(field)) for field in _FIELDS}\n'
)


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/self_code_diff.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit(
            "anchor not found: _simple normalized finding return")
    if text.count(OLD) != 1:
        raise SystemExit(
            "anchor not unique: _simple normalized finding return")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("self_code_diff_missing_line_default reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
