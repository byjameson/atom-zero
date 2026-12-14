"""Bank accounts with guarded deposits and withdrawals."""


class Account:
    """A named balance in cents."""

    def __init__(self, owner, balance=0):
        if balance < 0:
            raise ValueError("balance must be non-negative")
        self.owner = owner
        self.balance = balance

    def deposit(self, amount):
        """Add a positive amount to the balance."""
        if amount <= 0:
            raise ValueError("amount must be positive")
        self.balance += amount

    def withdraw(self, amount):
        """Remove a positive amount, rejecting overdrafts."""
        if amount <= 0:
            raise ValueError("amount must be positive")
        if amount > self.balance:
            raise ValueError("insufficient funds")
        self.balance -= amount
