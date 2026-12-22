# citation_gate._load_calibration leaks OverflowError on huge env calibration integers

In `src/atomzero/citation_gate.py`, `_load_calibration` catches `(OSError, ValueError, TypeError)` around JSON read and `_normalize_calibration(data)`; a valid env calibration JSON with a huge integer threshold (e.g. 10**400) raises `OverflowError` from `float(value)` out of gate construction instead of returning `(None, "")` and falling back to default profile.

`_load_calibration` must add `OverflowError` to the invalid-calibration except tuple and return `(None, "")`, causing CitationGate to fall back to the default profile labeled `invalid:<filename>` while preserving valid/corrupt/missing/non-UTF-8 env handling and explicit calibration behavior.
