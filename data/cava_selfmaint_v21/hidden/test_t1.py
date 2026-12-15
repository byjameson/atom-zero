import copy
import sys
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.briefing import build_briefing

NOW = datetime(2026, 11, 22, 9, 0)


def _session():
    return {"tasks": [
        {"id": 1, "text": "soon task", "status": "open",
         "due": "2026-11-25", "tags": ["work"]},
        {"id": 2, "text": "late task", "status": "open",
         "due": "2026-11-20", "tags": ["home"]},
        {"id": 3, "text": "no due", "status": "open"},
    ]}


def test_datetime_now_generated_is_formatted_string():
    brief = build_briefing(_session(), None, None, now=NOW)
    assert brief["generated"] == "2026-11-22 09:00"
    assert isinstance(brief["generated"], str)


def test_datetime_now_title_has_no_seconds():
    brief = build_briefing(_session(), None, None, now=NOW)
    first = brief["text"].splitlines()[0]
    assert first == "Daily brief - 2026-11-22 09:00"
    assert "09:00:00" not in brief["text"]


def test_string_and_none_now_unchanged():
    session = _session()
    text_now = build_briefing(
        session, None, None, now="2026-11-22 09:05")
    assert text_now["generated"] == "2026-11-22 09:05"
    assert text_now["open_task_count"] == 3
    assert text_now["due_soon_count"] == 1
    assert text_now["overdue_task_count"] == 1
    default = build_briefing(None, None, None)
    assert isinstance(default["generated"], str)
    assert default["generated"]
    assert default["weights_changed"] is False


def test_purity_and_idempotence():
    session = _session()
    before = copy.deepcopy(session)
    first = build_briefing(session, None, None, now=NOW)
    second = build_briefing(session, None, None, now=NOW)
    assert first == second
    assert session == before
