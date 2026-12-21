# lora.merge_adapter_state_dicts coercively accepts invalid ranks

In `src/atomzero/lora.py`, `merge_adapter_state_dicts` uses `int(rank)`,
truncating fractional floats, accepting numeric strings, and leaking
OverflowError for non-finite floats.

`merge_adapter_state_dicts` must validate `rank` as an integer (rejecting
booleans, numeric strings, non-integral floats, and non-finite floats with
`AdapterMergeError("rank must be an integer...")`) before loading adapters,
while preserving integral integer/float ranks, `None`, the `>= 1` bound, mode
validation, and empty-adapter validation.
