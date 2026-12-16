"""Reference fix for the tool registry missing-directory guard."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """        if not str(folder):
            raise ToolRegistryError("no registry directory")
"""

NEW = """        raw = directory if directory is not None else self.directory
        if not str(raw or "").strip():
            raise ToolRegistryError("no registry directory")
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/tool_registry.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: save missing-directory guard")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: save missing-directory guard")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("tool_registry_save_missing_directory reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
