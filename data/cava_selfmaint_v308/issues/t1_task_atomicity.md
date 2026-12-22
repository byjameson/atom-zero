# aisc_spec._validated_evidence leaks OverflowError on huge integer metrics

In `src/atomzero/aisc_spec.py`, `_validated_evidence` converts `raw` via `float(raw)` outside any OverflowError handler, so a profile with `brier=10**400` (or any METRIC_KEYS field with a huge int) leaks `OverflowError: int too large to convert to float` through `build_spec` and `collect_evidence` instead of a clean `ValueError`.

`_validated_evidence` must wrap `number = float(raw)` in `try/except OverflowError` and raise the existing metric-number `ValueError`, preserving valid numeric/bool/string/out-of-range/non-finite validation behavior.
