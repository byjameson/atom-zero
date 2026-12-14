# V3-T6 - claim sentences

Add `claim_sentences(text)` to `src/atomzero/claims.py`.

## Behavior

- Return the `text` strings from `extract_claims(text)`, in source order.
- Empty text or a fragment that `extract_claims` rejects returns `[]`.
- Do not change `extract_claims`.

Run `python -m pytest tests/test_cava_v3_t6.py -q`.
