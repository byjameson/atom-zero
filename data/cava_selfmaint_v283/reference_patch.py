"""Reference fix for answerability.extract_features non-finite rerank scores.

Target: src/atomzero/answerability.py:extract_features (lines 120-247 at
current HEAD). Non-finite rerank scores (NaN, +/-inf) and overflowing values
(huge ints) are converted directly to float, poisoning the feature vector with
NaN/inf (or raising OverflowError) so AnswerabilityGate.probability/evaluate
clamps NaN to maximum probability 1.0. Treat all non-finite/overflowing scores
as 0.0, matching the existing invalid-score fallback.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    scores = []
    for hit in hits:
        try:
            scores.append(float(hit.get("rerank_score") or 0.0))
        except (TypeError, ValueError):
            scores.append(0.0)
'''

NEW_BLOCK = '''    scores = []
    for hit in hits:
        try:
            score = float(hit.get("rerank_score") or 0.0)
        except (TypeError, ValueError, OverflowError):
            score = 0.0
        if not math.isfinite(score):
            score = 0.0
        scores.append(score)
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/answerability.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: extract_features scores loop")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: extract_features scores loop")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("answerability.extract_features non-finite score fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
