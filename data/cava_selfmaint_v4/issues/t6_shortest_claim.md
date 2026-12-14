# V4-T6 - shortest claim

Add `shortest_claim(text)` to `src/atomzero/claims.py`.

## Behavior

- Use the existing `extract_claims(text)` to split the text into claims.
- Return the `text` of the claim with the fewest characters.
- Ties keep the earlier claim in source order.
- Return `None` when there is no claim (empty or all fragments too short).

Run `python -m pytest tests/test_cava_v4_t6.py -q`.
