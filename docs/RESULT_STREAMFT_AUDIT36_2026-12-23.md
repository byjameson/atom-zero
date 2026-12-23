# RESULT: Streamft audit round 36 integration (2026-12-23)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit: `e4a5ab0` (`streamft: audit 36 fixes (query color copy guard,
eval mode restore, lm_resume step accounting)`).

## Changes (explicit paths)

- `streamft/spiking.py`: `SpikingLM.step` dropped the redundant
  `len(prev) >= 2` guard on the `query_color_copy` read block; `do_read`
  already enforces the mode-specific `need_prev` invariant (0 for
  `category_states`, 1 for `raw_boundaries`, 2 for separator mode), so early
  reads now perform query-color copying and expose color logits next step.
- `streamft/lm_resume.py`: `train_lm_shard` tracks `last_step = start_step`,
  updates to `i + 1` after each completed step, and uses it for final,
  KeyboardInterrupt, and exception checkpoints/log messages instead of
  `len(losses)` (which under-counted when history was default/empty/short).
- `streamft/easy.py`: `_eval_masked` saves `was_training = model.training`,
  sets `model.eval()`, and restores `model.train(was_training)` in a `finally`
  block so eval-mode models stay eval and exceptions do not leak modes.
- New separate hidden test files:
  `tests/test_streamft_audit36_spiking_query_color_copy.py` (9),
  `tests/test_streamft_audit36_easy_eval_mode_restore.py` (8),
  `tests/test_streamft_audit36_lm_resume_step_accounting.py` (10) - 27 tests
  copied from temp `streamft_audit36`.

## Verification

- Reference patches applied directly to parent `streamft/{spiking,easy,lm_resume}.py`
  (anchors count 1 each), `py_compile` ok.
- New hidden tests **27 passed** in 12.58 s.
- All `tests/test_streamft*.py` first run: **1342 passed, 1 failed** in 123.80 s
  - the single failure was the unrelated server test
  `test_streamft_audit22_verify_server_request_validation.py::test_control_unknown_path_returns_404_without_verify`,
  which passed 13/13 standalone immediately afterwards (transient). A clean
  full rerun of all 124 `tests/test_streamft*.py` files: **1343 passed,
  14 warnings in 151.32 s** (`streamft36_full_rerun.log` in the parent repo).
- Audit evidence: base->fixed hidden counts 4f/5p->9p (query color copy),
  7f/3p->10p (lm_resume step accounting), 4f/4p->8p (easy eval mode restore);
  targeted existing tests 37/65/41 passed on base and fixed mirrors; fixed
  mirror full existing suite 1316 passed; fresh patch apply matches fixed;
  probes captured.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
