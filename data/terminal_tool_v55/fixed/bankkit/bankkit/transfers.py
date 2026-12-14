"""Transfer fees and account-to-account transfers."""

FEE_TIERS = ((10000, 0), (5000, 1), (0, 2))


def transfer_fee(amount):
    """Return the fee in cents: 0% at 100+, 1% at 50+, 2% below 50."""
    for minimum, percent in FEE_TIERS:
        if amount >= minimum:
            return amount * percent // 100
    return 0


def transfer(source, target, amount):
    """Move amount from source to target, charging the fee to source."""
    fee = transfer_fee(amount)
    source.withdraw(amount + fee)
    target.deposit(amount)
    return fee
