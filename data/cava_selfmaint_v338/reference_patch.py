"""Reference fix for consensus._overlap Turkish dotted-I case folding.

Target: src/atomzero/consensus.py:_overlap lines 53:57.
_tokens lowercases with str.lower(), so Turkish "İ" becomes "i" plus a
combining dot and never matches an ASCII "i" token. Claims from two sources
that differ only in Turkish casing therefore fell below min_overlap and were
not clustered. The fix normalizes token sets with atomzero.morphology's
turkish_lower before computing the overlap ratio.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    a = _tokens(left)
    b = _tokens(right)
    if not a or not b:
        return 0.0
    return len(a & b) / min(len(a), len(b))
'''

NEW_BLOCK = r'''    from atomzero.morphology import turkish_lower

    a = {turkish_lower(token) for token in _tokens(left)}
    b = {turkish_lower(token) for token in _tokens(right)}
    if not a or not b:
        return 0.0
    return len(a & b) / min(len(a), len(b))
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/consensus.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(f"anchor not unique: _overlap count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("consensus._overlap Turkish case-fold fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
