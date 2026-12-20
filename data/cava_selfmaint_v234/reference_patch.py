"""Reference fix for web_research.wikipedia_research non-positive limit.

Target: src/atomzero/web_research.py:wikipedia_research (top-level function),
selected line 114 at HEAD 851c0474.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    api = f"https://{lang}.wikipedia.org/w/api.php"
'''

NEW_BLOCK = '''    if (isinstance(limit, bool) or not isinstance(limit, int)
            or limit <= 0):
        return []
    api = f"https://{lang}.wikipedia.org/w/api.php"
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/web_research.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: wikipedia_research api")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: wikipedia_research api")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("web_research wikipedia_research non-positive limit fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
