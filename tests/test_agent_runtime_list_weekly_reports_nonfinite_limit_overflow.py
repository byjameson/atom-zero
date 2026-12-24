"""Hidden audit75 tests: AgentSession._list_weekly_reports non-finite limit.

Target: atomzero/agent_runtime.py::AgentSession._list_weekly_reports().
limit conversion catches only (TypeError, ValueError); float('inf')/float('-inf')
raise OverflowError, escaping instead of returning the friendly error block
{"reply": "Report limit must be a positive integer.", ...}. Non-finite limits
must return that block; bad strings/None/nan, <=0 limits, integral floats,
clamping and default limit behavior stay unchanged. CPU-only deterministic.
"""
from __future__ import annotations

import pytest

from atomzero.agent_runtime import AgentSession

ERROR_REPLY = "Report limit must be a positive integer."


def _session(tmp_path=None):
    session = AgentSession.__new__(AgentSession)
    if tmp_path is not None:
        session.weekly_reports_path = str(tmp_path / "weekly_reports.json")
    return session


def _assert_limit_error(result):
    assert result == {
        "reply": ERROR_REPLY,
        "tool_calls": [],
        "sources": [],
        "evidence": [],
    }


# ---------------------------------------------------------------- defects

def test_defect_limit_positive_inf_returns_friendly_error():
    _assert_limit_error(_session()._list_weekly_reports(limit=float("inf")))


def test_defect_limit_negative_inf_returns_friendly_error():
    _assert_limit_error(_session()._list_weekly_reports(limit=float("-inf")))


def test_defect_nonfinite_limit_with_order_and_tag_returns_error():
    result = _session()._list_weekly_reports(
        limit=float("inf"), order="oldest", tag="#Work")
    _assert_limit_error(result)


def test_defect_nonfinite_limit_never_raises_overflow():
    session = _session()
    for limit in (float("inf"), float("-inf")):
        try:
            result = session._list_weekly_reports(limit=limit)
        except OverflowError:
            pytest.fail(f"OverflowError leaked for limit={limit}")
        assert result["reply"] == ERROR_REPLY


# ---------------------------------------------------------------- controls

def test_control_bad_strings_none_and_nan_unchanged():
    session = _session()
    for bad in ("abc", None, float("nan"), object()):
        _assert_limit_error(session._list_weekly_reports(limit=bad))


def test_control_zero_and_negative_limits_unchanged():
    session = _session()
    for bad in (0, -1, -50):
        result = session._list_weekly_reports(limit=bad)
        assert result == {
            "reply": "Report limit must be at least 1.",
            "tool_calls": [],
            "sources": [],
            "evidence": [],
        }


def test_control_integral_float_and_numeric_string_accepted(tmp_path):
    session = _session(tmp_path)
    for limit in (3.0, "3"):
        result = session._list_weekly_reports(limit=limit)
        assert result["tool_calls"][0]["name"] == "list_weekly_reports"
        assert result["tool_calls"][0]["limit"] == 3
        assert isinstance(result["reply"], str)


def test_control_large_limit_clamped_to_100(tmp_path):
    session = _session(tmp_path)
    result = session._list_weekly_reports(limit=1000)
    assert result["tool_calls"][0]["limit"] == 100


def test_control_default_limit_and_shape_unchanged(tmp_path):
    session = _session(tmp_path)
    result = session._list_weekly_reports()
    assert result["tool_calls"][0]["name"] == "list_weekly_reports"
    assert result["tool_calls"][0]["limit"] == 10
    assert result["tool_calls"][0]["sort"] == "newest"
    assert isinstance(result["reply"], str)
    assert isinstance(result["sources"], list)
    assert isinstance(result["evidence"], list)
