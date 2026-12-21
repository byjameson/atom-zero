# transformer.generate accepts invalid repetition_penalty values

In `src/atomzero/transformer.py`, `generate` applies `repetition_penalty`
without validation: `0`/NaN/False reach softmax and raise raw `RuntimeError`,
negatives and +Inf silently corrupt logits, `True` is accepted as `1.0`, and
strings raise `TypeError` during in-place division.

`generate` must reject boolean, non-numeric, non-finite or non-positive
`repetition_penalty` with `ValueError` before generation, while preserving
valid penalty outputs, sampling controls, `banned_ids` and stop behavior.
