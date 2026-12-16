import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

import atomzero.verifier_pipeline as vp


def test_sampled_format_candidate_is_labeled_format(monkeypatch):
    prompt = "Write this notice in lowercase: KEEP THE HATCH SHUT"
    bad = "KEEP THE HATCH SHUT"
    good = "keep the hatch shut"
    monkeypatch.setattr(vp, "generate_candidates", lambda *args, **kwargs: {
        "base": [bad, bad, bad],
        "format": [bad, good, bad],
        "hard": [bad, bad, bad],
    })
    result = vp.verify_prompt(None, None, prompt, samples=2,
                              repair=False, retries=False)
    assert result["source"] == "format"
    assert result["answer"] == good
    assert result["index"] == 4
    assert result["retry_used"] is False


def test_sampled_base_candidate_is_labeled_base(monkeypatch):
    prompt = "Write this notice in lowercase: KEEP THE HATCH SHUT"
    bad = "KEEP THE HATCH SHUT"
    good = "keep the hatch shut"
    monkeypatch.setattr(vp, "generate_candidates", lambda *args, **kwargs: {
        "base": [bad, bad, bad, good],
        "format": [bad, bad, bad, bad],
        "hard": [bad, bad, bad, bad],
    })
    result = vp.verify_prompt(None, None, prompt, samples=3,
                              repair=False, retries=False)
    assert result["source"] == "base"
    assert result["answer"] == good
    assert result["index"] == 3


def test_repair_source_is_still_labeled_repair(monkeypatch):
    prompt = "Write this notice in lowercase: KEEP THE HATCH SHUT"
    bad = "KEEP THE HATCH SHUT"
    monkeypatch.setattr(vp, "generate_candidates", lambda *args, **kwargs: {
        "base": [bad],
        "format": [bad],
        "hard": [bad],
    })
    result = vp.verify_prompt(None, None, prompt, samples=0,
                              repair=True, retries=False)
    assert result["source"] == "repair"
    assert result["answer"] == "keep the hatch shut"
