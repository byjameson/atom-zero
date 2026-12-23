# self_code.audit_tree max_per_kind type validation

In `src/atomzero/self_code.py`, `audit_tree()` only checks `if max_per_kind < 1`; non-numeric values leak TypeError and bool/float/non-finite values are accepted instead of raising ValueError('max_per_kind must be positive').

`audit_tree()` must reject non-int/bool/non-positive `max_per_kind` with `ValueError('max_per_kind must be positive')`; valid integer caps, root validation and findings stay unchanged.
