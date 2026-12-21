"""Reference fix for copy_tool.parse_rendered non-standard JSON constants.

Target: src/atomzero/copy_tool.py:parse_rendered
(lines 421:424 at HEAD 4888db3d; bug line 422).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''        try:
            parsed = json.loads(text, object_pairs_hook=_json_no_duplicates)
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid JSON: {exc}") from exc
'''

NEW_BLOCK = '''        try:
            parsed = json.loads(
                text, object_pairs_hook=_json_no_duplicates,
                parse_constant=lambda value: (_ for _ in ()).throw(
                    ValueError(f"invalid JSON constant: {value}")))
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid JSON: {exc}") from exc
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/copy_tool.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: copy_tool parse_rendered json")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: copy_tool parse_rendered json")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("copy_tool parse_rendered strict JSON constant fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
