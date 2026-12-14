def run_ledger(start, transactions):
    """Apply transactions in order and return the balance after each one.

    Withdrawals larger than the current balance are skipped but still leave a
    balance entry. Any kind other than "deposit" or "withdraw" raises
    ValueError.
    """
    balance = start
    history = []
    for kind, amount in transactions:
        if kind == "deposit":
            balance += amount
        elif kind == "withdraw":
            if amount <= balance:
                balance -= amount
        else:
            raise ValueError("unknown kind: " + str(kind))
        history.append(balance)
    return history
