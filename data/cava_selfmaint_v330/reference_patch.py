"""Reference fix for instruction_verifier._parse_starts_with quote choice.

Target: src/atomzero/instruction_verifier.py:_parse_starts_with lines 258:268.
The parser always returned the first quoted phrase in the prompt, even when an
earlier quoted example word appeared before the actual opening-word cue. The
fix selects the quote attached to a start/open/first/front/opener cue (before
or after the quote) and falls back to the first quote only when no quote is
cue-adjacent.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    quotes = list(_QUOTE_RE.finditer(low))
    if not quotes:
        return None
    # The opening-word instruction always mentions open/begin/start/first
    # (or an equivalent "opener"/"front"/"beginning" phrasing).
    if not _START_CUE_RE.search(low):
        return None
    word = quotes[0].group(1).strip().lower()
    if not word:
        return None
    return {"word": word}
'''

NEW_BLOCK = r'''    quotes = list(_QUOTE_RE.finditer(low))
    if not quotes:
        return None
    # The opening-word instruction always mentions open/begin/start/first
    # (or an equivalent "opener"/"front"/"beginning" phrasing).
    if not _START_CUE_RE.search(low):
        return None
    chosen = quotes[0]
    for quote in quotes:
        before = low[max(0, quote.start() - 48):quote.start()]
        after = low[quote.end():quote.end() + 48]
        if (re.search(
                r"\b(?:start|begin|open|lead|kick|first|opening|opener|"
                r"front|beginning)\b[^.!?]{0,30}$", before, re.I)
                or re.match(
                    r"\s*(?:first\b|comes?\b|opens?\b|"
                    r"(?:at\s+the\s+)?(?:front|opener|opening|beginning)\b)",
                    after, re.I)):
            chosen = quote
            break
    word = chosen.group(1).strip().lower()
    if not word:
        return None
    return {"word": word}
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/instruction_verifier.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: _parse_starts_with count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("instruction_verifier._parse_starts_with cue quote fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
