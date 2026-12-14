from bankkit.accounts import Account
from bankkit.transfers import transfer, transfer_fee


def test_transfer_fee_uses_the_matching_tier():
    assert transfer_fee(7500) == 75


def test_transfer_fee_is_free_above_threshold():
    assert transfer_fee(12000) == 0


def test_transfer_moves_money_and_charges_fee():
    source = Account("source", 1000)
    target = Account("target", 0)
    fee = transfer(source, target, 500)
    assert fee == 10
    assert source.balance == 490
    assert target.balance == 500
