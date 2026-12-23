# jepa.sadl_supply non-finite demand_zero

In `src/atomzero/jepa.py`, `sadl_supply()` checks `float(zero_value) <= 0`. NaN bypasses this comparison and produces a NaN loss; +inf also passes the check instead of raising the positive-demand ValueError.

Non-finite demand_zero (NaN/+inf, scalar or tensor) must raise `ValueError('demand_zero must be positive')`; zero/negative values still raise, valid positive scalar/tensor values return a finite loss, and gradients to hidden stay finite.
