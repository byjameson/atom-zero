# verifier_pipeline labels sampled adapter candidates as repairs

`verify_prompt` in `src/atomzero/verifier_pipeline.py` decides whether the
chosen candidate is an unchanged generated adapter answer with a hard-coded
`chosen < 3` index check. That assumes `generate_candidates` returned only one
greedy answer per adapter, but with `samples > 0` `_flatten` returns
`3 * (1 + samples)` entries (base first, then format, then hard), so a passing
sampled answer at index 3 or later is mislabeled `"repair"` instead of its
adapter name (`"base"`, `"format"` or `"hard"`).

Replace the `if chosen < 3 ...` / `elif ...` / `else` source-label block in
`verify_prompt` with a check that treats any chosen entry within the original
flattened list that still equals `flat[chosen]` as the original adapter
`names[chosen]` (`if chosen < len(flat) and candidates[chosen] == flat[chosen]`),
while leaving the `"repair"` and retry labels unchanged.
