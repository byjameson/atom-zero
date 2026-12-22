# lora.normalize_adapter_weights coercively mishandles invalid count

In `src/atomzero/lora.py`, `normalize_adapter_weights` checks `count <= 0`, accepting bool True as 1 and leaking TypeError for strings/floats/None instead of AdapterMergeError.

`normalize_adapter_weights(weights, count)` must reject boolean, non-integer, non-finite and non-positive count values with AdapterMergeError before arithmetic, while preserving equal/explicit/zero-weight normalization and existing weight validation errors.
