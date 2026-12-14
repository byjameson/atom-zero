def min_coins(coins, amount):
    """Return the fewest coins needed to make amount, or -1 if impossible."""
    if amount < 0:
        raise ValueError("negative amount")
    unreachable = amount + 1
    best = [0] + [unreachable] * amount
    for value in range(1, amount + 1):
        for coin in coins:
            if coin <= value:
                best[value] = min(best[value], best[value - coin] + 1)
    return -1 if best[amount] == unreachable else best[amount]
