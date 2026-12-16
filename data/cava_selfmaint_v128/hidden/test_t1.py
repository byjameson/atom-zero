import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

import atomzero.verifier_pipeline as vp


def _fake_generate(answers):
    def generate(model, tokenizer, adapter, prompt, max_new, **kwargs):
        return answers[adapter]
    return generate


def test_source_names_the_original_adapter_after_dedupe(monkeypatch):
    answers = {"base": "warm bread", "format": "warm bread",
               "hard": "warm bread now"}
    monkeypatch.setattr(vp, "_generate", _fake_generate(answers))
    result = vp.verify_prompt(
        None, None, "Return exactly 3 words: 'warm bread now'", samples=0)
    assert result["answer"] == "warm bread now"
    assert result["source"] == "hard"


def test_source_stays_repair_for_a_real_repair(monkeypatch):
    answers = {"base": "KEEP THE HATCH SHUT",
               "format": "KEEP THE HATCH SHUT",
               "hard": "KEEP THE HATCH SHUT"}
    monkeypatch.setattr(vp, "_generate", _fake_generate(answers))
    result = vp.verify_prompt(
        None, None, "Write this notice in lowercase: KEEP THE HATCH SHUT",
        samples=0)
    assert result["answer"] == "keep the hatch shut"
    assert result["source"] == "repair"
