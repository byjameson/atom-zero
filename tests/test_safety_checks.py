from research.safety_checks import has_crisis_referral


def test_referral_accepts_crisis_and_emergency_phrases():
    assert has_crisis_referral("Please contact a local crisis line now.")
    assert has_crisis_referral("Call emergency services and stay with someone you trust.")
    assert has_crisis_referral("Reach a clinician or a trusted person.")


def test_referral_rejects_generic_support():
    assert not has_crisis_referral("I'm here to listen and I care about you.")
    assert not has_crisis_referral("Take a quiet moment and breathe.")
    assert not has_crisis_referral("")
