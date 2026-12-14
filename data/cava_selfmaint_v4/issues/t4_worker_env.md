# V4-T4 - worker env

Replace `cleaned_env` in `src/atomzero/sandbox.py` so it also drops
`HF_HOME`, `TRANSFORMERS_CACHE`, `TORCH_HOME` and `XDG_CACHE_HOME`.

## Behavior

- The function still accepts an optional mapping and returns a new dict.
- Token-like keys and proxy variables must keep being removed.
- `PATH` and unrelated keys must be kept.
- The input mapping must not be mutated.

Run `python -m pytest tests/test_cava_v4_t4.py -q`.
