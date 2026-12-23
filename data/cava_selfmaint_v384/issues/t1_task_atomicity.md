# format_router._arith multiple expressions first match

In `src/atomzero/format_router.py`, _arith stops at the first non-year-range expression so a prompt with multiple arithmetic expressions answers only the first instead of leaving the reply unchanged.

Collect all non-year-range matches and return `None` unless exactly one expression remains.
