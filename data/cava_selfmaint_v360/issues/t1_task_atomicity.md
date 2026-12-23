# self_improve.run_loop persists invalid decision ledger

In `src/atomzero/self_improve.py`, run_loop can complete after rewriting/corrupting an invalid pre-existing decision ledger instead of failing before any ledger or scoreboard write.

Validate the pre-existing ledger first and raise ValueError for invalid entries before any ledger/scoreboard write; preserve valid ledger behavior and immutable persistence rules.
