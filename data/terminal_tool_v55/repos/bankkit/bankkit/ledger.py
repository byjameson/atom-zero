"""Append-only ledger with per-kind totals."""


class Ledger:
    """Records (kind, amount) entries and totals them by kind."""

    def __init__(self):
        self.entries = []

    def record(self, kind, amount):
        """Store a positive entry under the given kind."""
        if amount <= 0:
            raise ValueError("amount must be positive")
        self.entries.append((kind, amount))

    def total(self, kind):
        """Return the sum of all entries recorded under kind."""
        return sum(amount for entry_kind, amount in self.entries
                   if entry_kind == kind)
