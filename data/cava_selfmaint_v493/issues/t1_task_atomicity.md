# improvement.record_decision invalid existing ledger

In `src/atomzero/improvement.py`, `record_decision()` only checks that the ledger is a list and never validates existing entries with `verify_ledger()`; a ledger with forbidden content keys or malformed entries silently grows and becomes invalid.

Existing ledger entries must be validated before appending: forbidden content keys, non-dict/malformed/unknown-key/invalid-decision/version or partial gate entries raise ValueError and leave the ledger unchanged; valid empty/non-empty ledgers still append a verify_ledger-ok record; non-list ledger and invalid action/decision/note/timestamp errors stay unchanged.
