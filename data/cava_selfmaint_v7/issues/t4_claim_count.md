# V7-T4 claim count

Add `claim_count(text)` to `src/atomzero/claims.py`.

## Behavior

- Use the existing `extract_claims(text)`.
- Return the number of claims as an `int`.
- Empty or too-short text returns `0`.

Run `python -m pytest tests/test_cava_v7_t4.py -q`.
