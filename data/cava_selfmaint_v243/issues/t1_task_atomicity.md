# jepa.ema_update silently skips parameters and mutates before shape errors

In `src/atomzero/jepa.py`, `ema_update` zips `target.parameters()` and
`source.parameters()`. Extra parameters are silently ignored when counts
differ, and a later shape mismatch raises `RuntimeError` only after mutating
earlier parameters.

`jepa.ema_update` must validate that target and source have identical
parameter counts and shapes before mutating target, raising `ValueError` on
mismatch while preserving valid decay updates.
