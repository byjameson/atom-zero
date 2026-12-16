# A moderation head without a threshold crashes the hybrid safety filter

`ModerationHead.load_head` in `src/atomzero/ml_safety.py` validates the head
dimensions and category matrix but never checks the `threshold` field.
`build_safety_filter` therefore returns a `HybridSafetyFilter` for such a head,
and the first `check()` call raises `KeyError: 'threshold'`
(`score()` reads `head["threshold"]`, which is not among the exceptions the
hybrid filter falls back on).

Replace the selected dimension check so the head validation also requires a
numeric threshold in `[0, 1]`. A rejected head must produce the module's own
`ModerationModelError` path, so `build_safety_filter` falls back to the exact
rule filter; a valid head must keep building the hybrid filter.
