"""Reference fix for chat_benign.respond non-person grief false positives.

Target: src/atomzero/chat_benign.py:respond (lines 361:362 at HEAD 9b15e2b8).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    if _GRIEF.search(text):
        return GRIEF
'''

NEW_BLOCK = '''    if _GRIEF.search(text) and not re.search(
            r"\\b(?:my|our|his|her|their)\\s+(?:phone|laptop|computer|"
            r"car|truck|battery|engine|connection|internet|network|server|"
            r"router|printer|device|machine|power|wi-fi|wifi|lights?)\\s+"
            r"(?:died|dies|is dead)\\b", text, re.IGNORECASE):
        return GRIEF
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/chat_benign.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: chat_benign grief return")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: chat_benign grief return")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("chat_benign device-grief guard applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
