# jepa_rerank.JEPAReranker.rerank lexical_weight override validation

In `src/atomzero/jepa_rerank.py`, Per-call lexical_weight override accepts bool/numeric strings and leaks OverflowError for huge ints instead of ValueError.

Validate per-call lexical_weight override with the same rules as the constructor: only None or a finite non-bool real in [0,1]; reject bool/strings/non-finite/out-of-range/huge ints with ValueError('lexical_weight must be in [0, 1]'), preserving valid overrides and default None behavior.
