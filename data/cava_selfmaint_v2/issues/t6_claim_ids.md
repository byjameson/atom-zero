# V2-T6 - claim ids export

Add `export_claim_ids(claims, path)` to `src/atomzero/claims.py`.

## Behavior

- `claims` is an iterable of claim dictionaries as returned by
  `extract_claims`.
- Write a JSON array of `claim_id` strings sorted ascending.
- Return the number of ids written.
- Empty input writes `[]` and returns 0.
- Create the parent directory when it does not exist.
- Do not change `extract_claims`.

Run `python -m pytest tests/test_cava_v2_t6.py -q`.
