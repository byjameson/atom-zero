# V5-T6 - claim spans

Add `claim_spans(text)` to `src/atomzero/claims.py`.

## Behavior

- Use the existing `extract_claims(text)`.
- Return a list of `[start, end]` integer pairs in source order.
- `text[start:end]` must equal the claim text.
- Empty or too-short text returns `[]`.

Run `python -m pytest tests/test_cava_v5_t6.py -q`.
