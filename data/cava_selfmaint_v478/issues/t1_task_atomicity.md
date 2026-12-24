# ml_safety ModerationHead._embed non-finite validation

In `src/atomzero/ml_safety.py`, `ModerationHead._embed()` converts encoder values with float() but accepts NaN/inf vectors and leaks TypeError/IndexError for malformed/missing vectors. NaN embeddings flow into score() and produce a fake refuse verdict (`ml:1.000`) instead of ModerationModelError/rule fallback.

Non-finite, empty, non-numeric or missing embedding vectors must raise ModerationModelError; HybridSafetyFilter/check and build_safety_filter must fall back to the exact rule filter; finite vectors (incl. tolist), score and rule priority stay unchanged.
