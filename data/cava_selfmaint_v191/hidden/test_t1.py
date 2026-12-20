from __future__ import annotations

import pytest

from atomzero.doc_memory import retrieval_confidence


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), "NaN", "Infinity"])
def test_nonfinite_top_rerank_score_is_treated_as_zero(bad):
    hit = {
        "source": "launch.txt",
        "title": "Launch",
        "section": "",
        "chunk": "The launch code is L-7781.",
        "rerank_score": bad,
    }
    result = retrieval_confidence("what is the launch code?", [hit])
    assert result["score"] == pytest.approx(0.25)
    assert result["label"] == "low"


@pytest.mark.parametrize("bad", [float("nan"), float("-inf")])
def test_nonfinite_runner_up_does_not_inflate_the_margin(bad):
    hits = [
        {
            "source": "a.txt",
            "title": "",
            "section": "",
            "chunk": "The launch code is L-7781.",
            "rerank_score": 0.35,
        },
        {
            "source": "b.txt",
            "title": "",
            "section": "",
            "chunk": "The warranty period is 24 months.",
            "rerank_score": bad,
        },
    ]
    result = retrieval_confidence("zebra yak", hits)
    assert result["margin"] == pytest.approx(0.35)
    assert result["score"] == pytest.approx(round(0.65 * 0.35 + 0.10 * 0.35, 3))
    assert result["label"] == "low"


def test_control_finite_scores_and_existing_fallbacks_still_work():
    hits = [
        {
            "source": "launch.txt",
            "title": "Launch",
            "section": "",
            "chunk": "The launch code is L-7781.",
            "rerank_score": 0.9,
        },
        {
            "source": "launch.txt",
            "title": "Launch",
            "section": "",
            "chunk": "Another launch code note.",
            "rerank_score": 0.8,
        },
    ]
    result = retrieval_confidence("what is the launch code?", hits)
    assert result["score"] == pytest.approx(0.845)
    assert result["label"] == "high"
    assert retrieval_confidence("launch", []) == {
        "score": 0.0, "label": "none", "coverage": 0.0, "margin": 0.0}
    invalid = retrieval_confidence(
        "launch code",
        [{"chunk": "unrelated text", "title": "", "section": "",
          "rerank_score": "not-a-number"}],
    )
    assert invalid["score"] == pytest.approx(0.0)
    assert invalid["label"] == "low"
