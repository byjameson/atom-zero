# memory_extractor.parse_proposals accepts non-finite confidence values

In `src/atomzero/memory_extractor.py`, `parse_proposals` clamps confidence
with `min(1.0, max(0.0, float(...)))` without a finiteness check, turning
JSON `NaN`, `Infinity`, `-Infinity`, and overflowing literals (`1e400`) into
clamped `0.0`/`1.0` instead of using the normal invalid-confidence fallback
`0.5`.

`parse_proposals` must map non-finite confidence values to `0.5` while
preserving valid finite rounding, finite out-of-range clamping (`1.4 -> 1.0`,
`-0.4 -> 0.0`), bool/non-numeric fallback, dedupe, and `max_items`.
