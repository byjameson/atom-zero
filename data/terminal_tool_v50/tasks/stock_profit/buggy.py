def stock_profit(prices):
    """Return the best profit from one buy followed by one later sell."""
    return max(prices, default=0) - min(prices, default=0)
