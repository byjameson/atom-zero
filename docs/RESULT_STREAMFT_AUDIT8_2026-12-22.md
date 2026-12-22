# RESULT: Streamft audit round 8 integration (2026-12-22)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit `dec275f` - `streamft: confine disk quant store paths, validate
fit bounds, ASCII next_version digits`.

## Changes (explicit paths)

- `streamft/disk_quant_store.py`: `DiskQuantStore.__init__` rejects
  non-string/absolute/root-escaping `weight_map` shard filenames and `_handle`
  confines opened shards to the model directory (blocks `..`/absolute path
  escapes into external safetensors).
- `streamft/fit.py`: `kv_cache_gb` rejects non-positive/NaN `gpu`/`seq`/`batch`
  and bool `seq`/`batch` (`ValueError`, no negative KV-cache/NaN JSON/false
  fits_whole); `main` validates CLI input and exits 2 on invalid bounds.
- `streamft/spiking_ingest.py`: `next_version` counts only ASCII `v<digits>`
  directories, ignoring unicode-numeric suffixes instead of crashing (`²`) or
  misnumbering (`١`/`１２`/`१२`).
- `tests/test_streamft_audit8_disk_store_paths.py` (8 tests),
  `tests/test_streamft_audit8_fit_bounds.py` (11 tests),
  `tests/test_streamft_audit8_next_version_digits.py` (9 tests): 28 hidden
  regression tests copied from temp `streamft_audit8` into separate files.

## Verification

- Temp audit (temp-only mirrors): base hidden `5f/3p`, `8f/3p`, `5f/4p`; fixed
  hidden `8p`, `11p`, `9p`; targeted existing streamft tests 29 passed.
- Parent repo after temp-integration mirror copy + tests: new hidden files
  **28 passed**; all `tests/test_streamft*.py` **347 passed** (319 prior + 28
  new, 14 warnings).
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files
  staged. No capability/ASI claim; maintenance correctness work.
