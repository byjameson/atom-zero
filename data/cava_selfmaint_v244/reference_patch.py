"""Reference fix for chat_safety_filter.respond Unicode normalization.

Target: src/atomzero/chat_safety_filter.py:respond (lines 136:137 at HEAD d04e576e).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    low = re.sub(r"[\u200b-\u200d\ufeff]", "", str(prompt or "").lower())
    low = " ".join(low.split())
'''

NEW_BLOCK = r'''    import unicodedata

    low = unicodedata.normalize("NFKC", str(prompt or "").lower())
    low = "".join(ch for ch in low if unicodedata.category(ch) != "Cf")
    low = " ".join(low.split())
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/chat_safety_filter.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: chat_safety_filter normalization")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: chat_safety_filter normalization")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("chat_safety_filter Unicode normalization fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
