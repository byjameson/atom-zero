"""Reference fix for format_router._one_sentence abbreviation truncation.

Target: src/atomzero/format_router.py:_one_sentence (base lines 100-101).
The helper split at the first regex sentence boundary, so replies beginning
with a title abbreviation or initials ("Dr. Smith ...", "J. K. Rowling ...")
were cut to "Dr." / "J.". Scan candidate boundaries, skip tokens that are
common title abbreviations or dot-separated initials, and keep the first real
sentence boundary.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    parts = _SENTENCE_END.split(text, maxsplit=1)
    first = parts[0].strip()
'''

NEW_BLOCK = '''    first = text
    for boundary in _SENTENCE_END.finditer(text):
        prefix = text[:boundary.start()].rstrip()
        token = prefix.rsplit(None, 1)[-1] if prefix else ""
        if re.fullmatch(
                r"(?:dr|mr|mrs|ms|prof|sr|jr|st|vs|etc)\\.|(?:[a-z]\\.)+",
                token, re.IGNORECASE):
            continue
        first = prefix
        break
    first = first.strip()
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/format_router.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: _one_sentence split")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: _one_sentence split")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("format_router._one_sentence abbreviation fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
