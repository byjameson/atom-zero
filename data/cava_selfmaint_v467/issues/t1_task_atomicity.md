# numeric_router._money >4300-digit amount

In `src/atomzero/numeric_router.py`, `_money()` formats integral Decimal amounts with `f"${int(value)}"`; a >4300-digit integer hits Python's int-to-string conversion limit and raises ValueError from route_numeric instead of answering deterministically.

Huge integral Decimal amounts (including trailing .00) must format directly without the digit limit and route_numeric must return the exact budget answer; normal int/float/Decimal formatting, budget/time routes, 400-digit amounts and unhandled inputs stay unchanged.
