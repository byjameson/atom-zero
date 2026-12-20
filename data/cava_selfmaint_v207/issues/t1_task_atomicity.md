# improvement.verify_ledger accepts float version 1.0

In `src/atomzero/improvement.py`, `verify_ledger` checks the ledger record
version with equality (`entry.get("version") != 1` or equivalent), so a
float `version: 1.0` passes because `1.0 == 1` in Python. `verify_ledger`
returns `ok: True` and `summarize_ledger` accepts such a record even though
the ledger schema requires integer version 1.

Require `version` to be a real non-bool integer equal to 1 (reject float
`1.0`, booleans, strings and other values) while preserving valid records
and all other ledger validation/error reporting.
