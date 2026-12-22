# citation_gate._parse_threshold leaks OverflowError on huge integer thresholds

In `src/atomzero/citation_gate.py`, `_parse_threshold` catches only `(TypeError, ValueError)` around `float(value)`, so huge ints like `10**400`/`-(10**400)` leak `OverflowError` through `CitationGate(threshold=...)`, env `ATOMZERO_CITATION_THRESHOLD`, and `filter(...)` instead of falling back to the default 0.5.

`_parse_threshold` must catch `OverflowError` alongside `(TypeError, ValueError)` and return the existing `default`, keeping the finite check and `[0, 1]` clamp.
