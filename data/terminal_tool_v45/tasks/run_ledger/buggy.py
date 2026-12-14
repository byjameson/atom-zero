def run_ledger(start, transactions):
    """Apply transactions in order and return the balance after each one."""
    balance = start
    for kind, amount in transactions:
        balance += amount if kind == "deposit" else -amount
    return [balance]
