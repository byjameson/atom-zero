from datetime import datetime, timedelta
from types import SimpleNamespace

from atomzero import proactive as p

NOW = datetime(2026, 11, 23, 12, 0)


def test_ack_after_a_candidate_built_with_a_transient_config_keeps_reason():
    session = SimpleNamespace(human=SimpleNamespace(data={}))
    config = {"enabled": True}
    decision = p.should_initiate(session, now=NOW, config=config)
    assert decision["due"] is True
    assert decision["reason"] == "check_in"
    candidate = p.build_candidate(session, now=NOW, config=config)
    assert candidate["due"] is True
    assert candidate["proactive_id"].startswith("p_")
    state = p.ack(session, candidate["proactive_id"], now=NOW)
    assert state["last_reason"] == "check_in"
    later = p.next_tick(session, now=NOW + timedelta(minutes=181),
                        config=config)
    assert later["blocked_by"] == "duplicate"


def test_check_in_decision_is_still_due_with_transient_config():
    session = SimpleNamespace(human=SimpleNamespace(data={}))
    decision = p.should_initiate(session, now=NOW, config={"enabled": True})
    assert decision["due"] is True
    assert decision["reason"] == "check_in"
