# audit.run_audit OverflowError escapes per-spec error handling

In `src/atomzero/audit.py`, the except tuple is `(OSError, ValueError, TypeError, KeyError)`. An `OverflowError` raised while loading or auditing a spec escapes and aborts the whole audit; a mixed good/bad list produces no results at all.

Add `OverflowError` to the per-spec except tuple.
