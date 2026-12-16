"""Reference fix for load_tools on a non-object registry payload."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    tools = {}
"""

NEW = """    if not isinstance(payload, dict):
        raise AcceptedToolError(
            f"{source}: accepted tools must be a JSON object")
    tools = {}
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/accepted_tools.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: load_tools dict")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: load_tools dict")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("accepted_tools_load_tools_payload_type reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
