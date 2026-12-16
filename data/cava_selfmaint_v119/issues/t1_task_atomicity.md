# build_safety_filter raises when the optional ML backend import fails

`build_safety_filter` in `src/atomzero/ml_safety.py` promises that a missing or
broken ML head falls back to the exact rule-based `SafetyFilter`. It wraps
`ModerationHead` construction, `load_head()` and the optional preflight
embedding in a `try` that catches `ModerationModelError`, `OSError`,
`RuntimeError` and `ValueError`. When the optional encoder cannot be imported
(for example `torch` is not installed), `_embed` raises `ImportError` or
`ModuleNotFoundError`; neither is caught, so the function raises instead of
returning the rules filter. This breaks the documented opt-in behavior on
installs without the optional ML dependencies.

Add `ImportError` to the existing fallback exception tuple for this try block
(which also covers `ModuleNotFoundError`), so any missing/broken encoder path
returns the exact rule-based `SafetyFilter`. Keep the `prefer_ml` early return,
head construction and loading, preflight embedding, successful
`HybridSafetyFilter` return and all existing fallback cases unchanged.
