# adapter_candidates._metric_pair leaks AttributeError on non-object baseline/adapter

In `src/atomzero/adapter_candidates.py`, `_metric_pair` returns `comparison["baseline"]` and `comparison["adapter"]` without checking they are mappings; `evaluate_candidate` then calls `baseline.get(...)`/`adapter.get(...)` and leaks `AttributeError` for string/list/None/int values instead of returning the documented `invalid_comparison` gate result.

`_metric_pair` must raise `ValueError("comparison baseline and adapter must be objects")` unless both baseline and adapter are dicts, letting `evaluate_candidate`'s existing ValueError handler return `status="invalid"`, `ok=False`, `promotable=False`, with `invalid_comparison` reason, while preserving valid comparisons, models format and gating.
