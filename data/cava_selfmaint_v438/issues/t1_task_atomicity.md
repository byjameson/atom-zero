# improvement._gate_fields method type validation

In `src/atomzero/improvement.py`, `_gate_fields()` coerces `gate['method']` with `str(...)`, so truthy non-string values (int, bool, list, dict, float) are accepted and written as `gate_method` strings into decision records even though the ledger contract requires a non-empty string method.

`_gate_fields()` must require `method` to be a non-empty string after stripping (raise `ValueError('gate.method is required')` for non-strings/missing/blank) and strip/truncate to 80 chars; valid gate recording and existing gate count/approval validations stay unchanged.
