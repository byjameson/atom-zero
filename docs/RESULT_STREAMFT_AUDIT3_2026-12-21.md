# RESULT: Streamft audit round 3 integration (2026-12-21)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit `919d31d` - `streamft: preserve grow_width modules, validate
verify bounds, clearer adapter load errors`.

## Changes (explicit paths)

- `streamft/spiking.py`: `SpikingConfig.scale_dim` preserves original score
  scaling dimension; `SpikingLM` uses `_score_scale = sqrt(scale_dim)` for
  attention, copy/color/memory logits so width growth does not alter softmax
  temperatures.
- `streamft/spiking_grow.py`: `grow_width` records `scale_dim=old_dim` when
  unset, copies every width-dependent shared module (`attn_q/k/v`, memory
  name/write/key/val/query, slot key/val/query/output, learned boundary
  modules) into the grown model and copies scalar readout scales
  (`copy_scale`, `mem_scale`, `color_copy_scale`), preserving exact step-zero
  logits for all configured architectures.
- `streamft/spiking_knowledge.py`: `verify` rejects non-numeric/bool or
  out-of-range `threshold` and bool/non-int or `< 1` `min_support`; CLI
  `verify` converts these into clean `SystemExit` messages.
- `streamft/merge.py`: `load_merge_adapter` converts corrupt/malformed adapter
  load failures (including unpickling/KeyError/TypeError) into
  `SystemExit("could not load adapter ...")`.
- `tests/test_streamft_audit3_grow_width.py` (9 tests),
  `tests/test_streamft_audit3_verify_bounds.py` (12 tests),
  `tests/test_streamft_audit3_merge_adapter.py` (12 tests): 33 hidden
  regression tests from temp `streamft_audit3` in separate files.

## Verification

- Temp audit (temp-only mirrors): base hidden `5f/4p`, `7f/5p`, `5f/7p`;
  fixed hidden `9p`, `12p`, `12p`; targeted existing tests 35/7/34 passed.
- Parent repo after temp-integration mirror copy + tests: new hidden files
  **33 passed**; all `tests/test_streamft*.py` **190 passed** (157 prior + 33
  new, 14 warnings).
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files
  staged. No capability/ASI claim; maintenance correctness work.
