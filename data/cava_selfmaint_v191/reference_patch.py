"""Reference fix: retrieval_confidence must ignore non-finite rerank scores.

Target: src/atomzero/doc_memory.py:retrieval_confidence (top-level function, --replace)
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_FUNCTION = '''def retrieval_confidence(query: str, hits: list[dict]) -> dict:
    """Return a transparent 0..1 retrieval match score and a label.

    This is a heuristic, not a calibrated probability. It combines the top
    rerank score, query-term coverage in the winning chunk and the margin over
    the runner-up, so a weak or ambiguous match is visible in the product.
    """
    if not hits:
        return {"score": 0.0, "label": "none", "coverage": 0.0,
                "margin": 0.0}
    top = hits[0]
    try:
        top_score = float(top.get("rerank_score") or 0.0)
    except (TypeError, ValueError):
        top_score = 0.0
    terms = _query_terms(query)
    coverage = _term_coverage(
        terms, f"{top.get('title', '')} {top.get('section', '')} "
                f"{top.get('chunk', '')}")
    second = 0.0
    if len(hits) > 1:
        try:
            second = float(hits[1].get("rerank_score") or 0.0)
        except (TypeError, ValueError):
            second = 0.0
    margin = max(0.0, min(1.0, top_score - second))
    score = max(0.0, min(
        1.0, 0.65 * top_score + 0.25 * coverage + 0.10 * margin))
    if score >= 0.55:
        label = "high"
    elif score >= 0.32:
        label = "medium"
    else:
        label = "low"
    return {"score": round(score, 3), "label": label,
            "coverage": round(coverage, 3), "margin": round(margin, 3)}
'''

NEW_FUNCTION = '''def retrieval_confidence(query: str, hits: list[dict]) -> dict:
    """Return a transparent 0..1 retrieval match score and a label.

    This is a heuristic, not a calibrated probability. It combines the top
    rerank score, query-term coverage in the winning chunk and the margin over
    the runner-up, so a weak or ambiguous match is visible in the product.
    """
    if not hits:
        return {"score": 0.0, "label": "none", "coverage": 0.0,
                "margin": 0.0}
    top = hits[0]
    try:
        top_score = float(top.get("rerank_score") or 0.0)
    except (TypeError, ValueError):
        top_score = 0.0
    if not math.isfinite(top_score):
        top_score = 0.0
    terms = _query_terms(query)
    coverage = _term_coverage(
        terms, f"{top.get('title', '')} {top.get('section', '')} "
                f"{top.get('chunk', '')}")
    second = 0.0
    if len(hits) > 1:
        try:
            second = float(hits[1].get("rerank_score") or 0.0)
        except (TypeError, ValueError):
            second = 0.0
        if not math.isfinite(second):
            second = 0.0
    margin = max(0.0, min(1.0, top_score - second))
    score = max(0.0, min(
        1.0, 0.65 * top_score + 0.25 * coverage + 0.10 * margin))
    if score >= 0.55:
        label = "high"
    elif score >= 0.32:
        label = "medium"
    else:
        label = "low"
    return {"score": round(score, 3), "label": label,
            "coverage": round(coverage, 3), "margin": round(margin, 3)}
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/doc_memory.py"
    text = path.read_text(encoding="utf-8")
    if OLD_FUNCTION not in text:
        raise SystemExit("anchor not found: retrieval_confidence")
    if text.count(OLD_FUNCTION) != 1:
        raise SystemExit("anchor not unique: retrieval_confidence")
    path.write_text(text.replace(OLD_FUNCTION, NEW_FUNCTION, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("doc_memory retrieval_confidence non-finite score reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
