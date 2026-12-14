import pytest

from bankkit.accounts import Account


def test_deposit_and_withdraw_update_balance():
    account = Account("ada", 500)
    account.deposit(250)
    account.withdraw(100)
    assert account.balance == 650


def test_withdraw_rejects_insufficient_funds():
    account = Account("ada", 100)
    with pytest.raises(ValueError):
        account.withdraw(101)
    assert account.balance == 100
