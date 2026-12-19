from datetime import datetime, timedelta
from types import SimpleNamespace


def _tick_and_ack():
    from atomzero import proactive as p

    session = SimpleNamespace(human=SimpleNamespace(data={}))
    config = {"enabled": True}
    now = datetime(2026, 11, 23, 12, 0)
    tick = p.next_tick(session, now=now, config=config)
    assert tick["due"] is True
    state = p.ack(session, tick["proactive_id"], now=now)
    return p, session, config, now, state


def test_ack_after_a_transient_config_keeps_the_shown_reason():
    p, session, config, now, state = _tick_and_ack()
    assert state["last_reason"] == "check_in"


def test_the_shown_reason_still_suppresses_a_duplicate_tick():
    p, session, config, now, _state = _tick_and_ack()
    later = p.next_tick(session, now=now + timedelta(minutes=181),
                        config=config)
    assert later["blocked_by"] == "duplicate"
