# citation_gate.CitationGate.__init__ leaks OverflowError on huge explicit calibration integers

In `src/atomzero/citation_gate.py`, An explicit calibration object with a JSON-derived huge integer threshold (e.g. `10**400`) makes `_normalize_calibration`'s `float(value)` raise `OverflowError`, but `__init__` catches only `(ValueError, TypeError)`, crashing gate construction instead of falling back to env calibration/default profile.

`CitationGate.__init__` must catch `OverflowError` when normalizing explicit calibration data and fall back to the env calibration/default profile exactly like other invalid explicit shapes, remaining usable for probability/filter calls, while preserving valid explicit custom calibration, env precedence and existing fallback/label behavior.
