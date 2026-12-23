# reliability._support_ratio huge-int count OverflowError

In `src/atomzero/reliability.py`, _support_ratio converts huge non-negative int counts to float via 0.5*weak and raises OverflowError, crashing summarize/CLI on a valid ledger.

Compute ratio with exact integer numerator/denominator (2*supported + weak) / (2*claims) so every JSON-valid non-negative integer count works without OverflowError, preserving ratio formula and status thresholds.
