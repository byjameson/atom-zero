# adapter_candidates.build_candidate leaks OverflowError on huge eval_ratio/infinite seed

In `src/atomzero/adapter_candidates.py`, `build_candidate` converts `eval_ratio` via `float(...)` and `seed` via integer conversion without catching `OverflowError`, so `eval_ratio=10**400` or `seed=float('inf')/-inf` raise `OverflowError` instead of the documented `ValueError`.

`build_candidate` must wrap numeric conversions in `try/except (OverflowError, ValueError)` and raise clean `ValueError` for invalid numeric arguments, preserving all valid split/seed/ratio behavior.
