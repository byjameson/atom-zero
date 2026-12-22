# CitationGate.probability leaks OverflowError on huge integer scores

In `src/atomzero/citation_gate.py`, CitationGate.probability calls float(raw_score) without catching OverflowError, so scores such as 10**400 or -(10**400) raise OverflowError instead of returning 0.0 like other unconvertible/non-finite scores.

CitationGate.probability must catch OverflowError around float(raw_score) and return 0.0, preserving finite interpolation, clamping, non-finite/string/invalid-type fallbacks, custom ranges, monotonicity and determinism.
