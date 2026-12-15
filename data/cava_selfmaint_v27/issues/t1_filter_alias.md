# V27-T1 CitationGate.filter aliases nested hit dicts and lists

Repair the accepted-hit loop (top-level statement 8) of
`CitationGate.filter(...)` in `src/atomzero/citation_gate.py` with a region
edit.

## Current defect

`item = dict(hit)` copies only the top level. Nested dicts (for example `meta`)
and lists (for example `tags`) remain aliased to the caller's hit. Mutating
`accepted[0]["meta"]` or `accepted[0]["tags"]` after filtering mutates the
caller's hit.

## Required behavior

- Returned accepted hits are independent snapshots: mutating nested dicts or
  lists on an accepted hit must not change the caller's input hit.
- All existing gate behavior stays unchanged: identity/threshold decisions,
  shadow/off/no-rerank behavior, accepted/dropped counts, probabilities,
  metadata fields and `citation_probability`/`citation_threshold` annotations.
- Non-mapping nested values are preserved unchanged rather than dropped or
  mutated.
- `filter` must not mutate the caller's `hits` list or hit dicts.
- Replace only the selected accepted-hit loop region; keep the method
  signature and return shape. Do not change other methods.

Run `python -m pytest tests/test_cava_v27_t1.py -q`.
