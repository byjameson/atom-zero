def stock_profit(prices):
    """Return the best profit from one buy followed by one later sell."""
    if not prices:
        return 0
    lowest = prices[0]
    best = 0
    for price in prices[1:]:
        if price < lowest:
            lowest = price
        elif price - lowest > best:
            best = price - lowest
    return best
