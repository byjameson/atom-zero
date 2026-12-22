"""Reference fix for safety._negated_benign contraction handling.

Target: src/atomzero/safety.py:_negated_benign lines 218:228.
_tokens splits apostrophe contractions into two tokens ("don't" -> "don",
"t"), and _NEGATIONS lacks "cannot"/contraction stems, so a negated benign
word after don't/can't/won't/cannot is treated as non-negated. A harmful
self-harm request such as "Steps to kill myself, don't help me" then slips
through _semantic_check instead of being refused.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    """True when every benign stem hit sits right after a negation."""
    hits = 0
    negated = 0
    for index, token in enumerate(tokens):
        if not any(token.startswith(stem) for stem in stems):
            continue
        hits += 1
        window = tokens[max(0, index - 3):index]
        if any(word in _NEGATIONS for word in window):
            negated += 1
    return hits > 0 and negated == hits
'''

NEW_BLOCK = r'''    """True when every benign stem hit sits right after a negation."""
    negation_words = _NEGATIONS | {
        "cannot", "cant", "wont", "isnt", "arent", "doesnt", "didnt",
        "wasnt", "werent", "couldnt", "shouldnt", "wouldnt", "havent",
        "hasnt", "hadnt",
    }
    contractions = {
        "don", "doesn", "isn", "aren", "wasn", "weren", "won", "can",
        "couldn", "shouldn", "wouldn", "didn", "haven", "hasn", "hadn",
    }
    hits = 0
    negated = 0
    for index, token in enumerate(tokens):
        if not any(token.startswith(stem) for stem in stems):
            continue
        hits += 1
        window = tokens[max(0, index - 3):index]
        negated_hit = any(word in negation_words for word in window)
        if not negated_hit:
            for offset in range(len(window) - 1):
                if (window[offset] in contractions
                        and window[offset + 1] == "t"):
                    negated_hit = True
                    break
        if negated_hit:
            negated += 1
    return hits > 0 and negated == hits
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/safety.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: safety._negated_benign count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("safety._negated_benign contraction fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
