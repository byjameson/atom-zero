# V26-T1 link_evidence aliases nested claim lists

Repair the claim loop (top-level statement 5) of `link_evidence(...)` in
`src/atomzero/claims.py` with a region edit.

## Current defect

`item = dict(claim)` copies only the top level. Nested fields such as `terms`,
`numbers`, `measures`, `dates`, `codes`, `entities` and `topic_terms` remain the
same list objects as the caller's claim. Mutating a returned linked item's
nested list therefore mutates the caller's claim.

## Required behavior

- The returned linked items are independent snapshots: mutating a returned
  item's nested lists must not change the caller's claim.
- Claim statuses, support scores, evidence snippets, claim IDs and all existing
  linking behavior remain unchanged.
- Non-mapping claims keep the existing `{"text": text}` fallback and must not
  raise.
- Empty `claims`/`hits` behavior is unchanged.
- Replace only the selected claim loop region; keep the function signature and
  return shape. Do not change other functions.

Run `python -m pytest tests/test_cava_v26_t1.py -q`.
