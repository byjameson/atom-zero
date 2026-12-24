"""Hidden audit87 tests: priority._age_days extreme timezone overflow."""
from __future__ import annotations

from datetime import datetime, timezone

from atomzero.priority import _age_days

NOW = datetime(2025, 1, 1, tzinfo=timezone.utc)


def test_age_days_min_boundary_positive_offset_overflow():
    assert _age_days({"valid_from": "0001-01-01T00:00:00+23:59"}, NOW) == 0.0


def test_age_days_min_boundary_small_positive_offset_overflow():
    assert _age_days({"valid_from": "0001-01-01T00:00:00+00:01"}, NOW) == 0.0


def test_age_days_min_boundary_positive_offset_14h_overflow():
    assert _age_days({"valid_from": "0001-01-01T00:00:00+14:00"}, NOW) == 0.0


def test_age_days_max_boundary_negative_offset_overflow():
    assert _age_days({"valid_from": "9999-12-31T23:59:59-23:59"}, NOW) == 0.0


def test_age_days_max_boundary_small_negative_offset_overflow():
    assert _age_days({"valid_from": "9999-12-31T23:59:59-00:01"}, NOW) == 0.0


def test_age_days_max_boundary_negative_offset_14h_overflow():
    assert _age_days({"valid_from": "9999-12-31T23:59:59-14:00"}, NOW) == 0.0


def test_age_days_min_boundary_negative_offset_is_valid():
    assert _age_days({"valid_from": "0001-01-01T00:00:00-23:59"}, NOW) > 0.0


def test_age_days_invalid_offset_returns_zero():
    assert _age_days({"valid_from": "0001-01-01T00:00:00+24:00"}, NOW) == 0.0


def test_age_days_utc_z_date():
    assert _age_days({"valid_from": "2024-12-22T00:00:00Z"}, NOW) == 10.0


def test_age_days_naive_date_is_utc():
    assert _age_days({"valid_from": "2024-12-22T00:00:00"}, NOW) == 10.0


def test_age_days_positive_offset_normal_date():
    assert _age_days({"valid_from": "2024-12-22T03:00:00+03:00"}, NOW) == 10.0


def test_age_days_future_date_clamps_to_zero():
    assert _age_days({"valid_from": "9999-12-31T23:59:59+23:59"}, NOW) == 0.0
