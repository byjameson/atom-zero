# T6 - claims JSON export

Add `export_claims(claims, path)` to `src/atomzero/claims.py`.

## Behavior

- `claims` is an iterable of claim dictionaries as returned by
  `extract_claims` (keys `claim_id`, `text`, `start`, `end`).
- Write a JSON array sorted by `claim_id`, using exactly these keys in each
  object: `claim_id`, `text`, `start`, `end`.
- Return the number of claims written.
- An empty input writes `[]` and returns 0.
- Create the parent directory when it does not exist.
- The function does not call a model and does not change `extract_claims`.

Run `python -m pytest tests/test_cava_t6.py -q`.
