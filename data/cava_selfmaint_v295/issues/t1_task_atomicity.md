# numeric_router._amount converts huge finite dollar amounts to float infinity

In `src/atomzero/numeric_router.py`, `_amount` returns `float(text.replace(",", ""))`; a 400-digit dollar amount becomes `inf`, so `route_numeric` budget answers raise `OverflowError: cannot convert float infinity to integer` from `_money`/`int(value)` instead of returning the budget answer.

`_amount` must parse the amount with `decimal.Decimal` (commas removed) and convert `InvalidOperation` into the existing `ValueError` shape, preserving exact huge amounts through `_money`/`_budget_answer` and normal comma/decimal formatting, comparisons, time routing, fallback and invalid-amount behavior.
