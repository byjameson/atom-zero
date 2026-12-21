# drift.compare_profiles leaks OverflowError on huge integers

In `src/atomzero/drift.py`, `compare_profiles` converts metrics/policy/
threshold values with float() and huge integers raise raw OverflowError; CLI
crashes instead of returning input error 2.

`compare_profiles` (and its `main` CLI) must convert unrepresentable huge
integer metric/policy/threshold values into a `ValueError`/CLI input error
(return code 2) instead of leaking `OverflowError`, while preserving normal
comparisons, alerts, huge sample counts, and existing nan/inf validation.
