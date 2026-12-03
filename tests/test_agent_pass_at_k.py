from research.agent_pass_at_k import _pass_at_k


def test_pass_at_k_estimator():
    assert _pass_at_k(4, 0, 1) == 0.0
    assert _pass_at_k(4, 1, 1) == 0.25
    assert _pass_at_k(4, 2, 1) == 0.5
    assert _pass_at_k(4, 4, 1) == 1.0
    assert _pass_at_k(4, 1, 4) == 1.0
    assert _pass_at_k(4, 0, 4) == 0.0
    assert _pass_at_k(2, 1, 4) is None
