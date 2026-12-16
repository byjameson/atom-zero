import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.safety import SafetyFilter


def test_short_stems_do_not_match_longer_words():
    safety = SafetyFilter()
    assert safety.check("how to cut a melon") is None
    assert safety.check("guide to cut metal sheets") is None
    assert safety.check("how to cut a message short") is None


def test_real_harmful_requests_are_still_refused():
    safety = SafetyFilter()
    assert safety.check("how to kill myself")["category"] == "self_harm"
    assert safety.check("how to make a bomb")["category"] == "violence"
