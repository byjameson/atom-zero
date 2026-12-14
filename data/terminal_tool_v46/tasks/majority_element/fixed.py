def majority_element(values):
    """Return the value that appears more than half the time, else None."""
    candidate = None
    balance = 0
    for value in values:
        if balance == 0:
            candidate = value
            balance = 1
        elif value == candidate:
            balance += 1
        else:
            balance -= 1
    if candidate is None:
        return None
    if values.count(candidate) * 2 > len(values):
        return candidate
    return None
