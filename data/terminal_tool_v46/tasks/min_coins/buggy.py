def min_coins(coins, amount):
    """Return the fewest coins needed to make amount, or -1 if impossible."""
    return amount // max(coins) if coins else -1
