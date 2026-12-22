# RESULT: Streamft audit round 14 integration (2026-12-22)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit - `streamft: atomic watch promote, validate adapter shapes,
ignore non-LoRA extras`.

## Changes (explicit paths)

- `streamft/spiking_watch.py`: `promote()` copies the accepted checkpoint into
  a sibling `.promoting` staging directory first, moves any existing active
  directory to `.previous`, swaps staging into place, restores backup on swap
  failure and deletes backup only after success; a failed copy leaves the
  currently active model directory, `watch_state` and `active.json` untouched.
- `streamft/lora.py`: `apply_adapter()` validates checkpoint/lora/config
  mappings and integer ranks, derives expected `.A`/`.B` names and shapes from
  target Linear modules before mutating the model, and rejects missing, extra
  or wrong-shape/non-tensor LoRA tensors with `ValueError` instead of silently
  applying a partial/no-op adapter or leaking RuntimeError/AttributeError;
  model remains unwrapped on failure.
- `streamft/checkpoint.py`: `_adapter_shape_problems()` skips non-string keys
  and keys not ending in `.A`/`.B` before tensor/dim checks, so ignored extras
  no longer make an otherwise valid adapter checkpoint fail shape audit or
  become non-resumable; `.A`/`.B` pair/rank checks unchanged.
- `tests/test_streamft_audit14_watch_promote_atomic.py` (8 tests),
  `tests/test_streamft_audit14_lora_shape_mismatch.py` (12 tests),
  `tests/test_streamft_audit14_checkpoint_ignored_shape.py` (10 tests): 30
  hidden regression tests copied from temp `streamft_audit14` into separate
  files.

## Verification

- Combined temp integration mirror (`integrate_streamft14`, copies of parent
  `streamft/*.py` + `pyproject.toml`, all 3 reference patches applied via
  `--repo`, each anchor count 1): applied cleanly, py_compile ok.
- Parent repo new hidden files **30 passed**; all `tests/test_streamft*.py`
  **543 passed** (513 prior + 30 new, 14 warnings) in 67.1 s.
- Temp audit evidence: individual base->fixed hidden counts 4f/4p -> 8p (atomic
  promote), 8f/4p -> 12p (LoRA shape mismatch), 5f/5p -> 10p (ignored extras);
  existing full streamft suite 513 passed on base and integrated mirror; probes
  captured before/after.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
