# V5-T4 - sensitive key

Add `is_sensitive_key(key)` to `src/atomzero/sandbox.py`.

## Behavior

- Return `True` when the key matches the module's existing token-like pattern
  (`_SENSITIVE_KEY_RE`), else `False`.
- The check is case-insensitive.
- Convert non-string keys to text before matching.
- `PATH` and unrelated keys are not sensitive.

Run `python -m pytest tests/test_cava_v5_t4.py -q`.
