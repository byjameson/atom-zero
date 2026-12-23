# instruction_repair._int_value overflow

In `src/atomzero/instruction_repair.py`, `_int_value()` calls `int(value)` inside `except (TypeError, ValueError)`; non-finite values such as `float('inf')`, JSON `1e400` or `Decimal('Infinity')` raise `OverflowError`, escaping `repair_candidates()` instead of treating the count as invalid (None).

Overflowing `_int_value()` values must return `None` and leave `repair_candidates()` candidates unchanged; valid integer, numeric-string, float truncation, bool and nan handling stays unchanged.
