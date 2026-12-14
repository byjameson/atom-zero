import pytest

from buggy import run_ledger


def test_deposit_and_withdraw_history():
    assert run_ledger(100, [("withdraw", 30), ("deposit", 5)]) == [70, 75]


def test_overdraft_is_skipped():
    assert run_ledger(50, [("withdraw", 80), ("deposit", 10)]) == [50, 60]


def test_empty_history():
    assert run_ledger(0, []) == []


def test_single_deposit():
    assert run_ledger(20, [("deposit", 5)]) == [25]


def test_repeated_overdraft_attempts():
    assert run_ledger(10, [("withdraw", 10), ("withdraw", 1), ("withdraw", 5)]) == [0, 0, 0]


def test_unknown_kind_rejected():
    with pytest.raises(ValueError):
        run_ledger(10, [("transfer", 5)])
