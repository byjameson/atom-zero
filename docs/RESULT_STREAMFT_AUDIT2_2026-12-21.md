# RESULT: Streamft audit round 2 integration (2026-12-21)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit `7639963` - `streamft: validate fixed_batches/data window bounds
and support bare append_jsonl paths`.

## Changes (explicit paths)

- `streamft/spiking_ingest.py`: `fixed_batches` validates `seq`/`n`/`batch`
  are positive non-bool integers (`TypeError` for bool/non-int, `ValueError`
  for `<= 0`) before sampling, preventing empty batches making `evaluate_bpb`
  report `bpb=0` and the ingest gate accept unconditionally.
- `streamft/data.py`: added `_window_bound`; `chunks_from_tokens` and
  `samples_from_tokens` validate positive non-bool integer `seq_len` and
  non-negative non-bool integer `max_chunks`/`max_samples` (None allowed),
  avoiding `ZeroDivisionError`, invalid-shape `RuntimeError` and bool coerced
  as 1.
- `streamft/metrics.py`: `append_jsonl` only calls `os.makedirs` when
  `os.path.dirname(path)` is non-empty, so bare filenames no longer raise
  `FileNotFoundError`.
- `tests/test_streamft_audit2_fixed_batches.py` (11 tests),
  `tests/test_streamft_audit2_data_bounds.py` (13 tests),
  `tests/test_streamft_audit2_metrics.py` (7 tests): 31 hidden regression tests
  from temp `streamft_audit2` placed in separate files to avoid helper-name
  collisions.

## Verification

- Temp audit (temp-only mirrors): base hidden `8 failed, 3 passed` /
  `8 failed, 5 passed` / `4 failed, 3 passed`; fixed hidden `11 passed` /
  `13 passed` / `7 passed`; existing `tests/test_streamft*.py` 126 passed.
- Parent repo after apply + test files: targeted new + prior bounds
  (`tests/test_streamft_audit2_*.py tests/test_streamft_bounds_limits.py`)
  **54 passed**; all `tests/test_streamft*.py` **157 passed** (126 prior + 31
  new).
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files
  staged. No capability/ASI claim; maintenance correctness work.
