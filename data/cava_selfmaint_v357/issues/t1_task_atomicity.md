# citation_gate.CitationGate.filter huge-int rerank_score overflows

In `src/atomzero/citation_gate.py`, filter crashes with OverflowError when hit rerank_score is an oversized integer instead of treating unconvertible scores as missing None.

Catch conversion failures including OverflowError when converting rerank_score, treat unconvertible values as missing (None), keep unscored hits without crashing like invalid strings and non-finite floats, preserving valid score behavior.
