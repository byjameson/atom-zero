# RESULT: Streamft audit round 13 integration (2026-12-22)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit - `streamft: mask user window state, reject empty verify-server
token, validate window bounds`.

## Changes (explicit paths)

- `streamft/spiking_cli.py`: `mask_user_labels(y, user_id, assistant_id, x=None)`
  validates 2-D/matching shapes, seeds turn state from aligned input window
  `x[:, 0]` when it is a role token, infers initial state for mid-turn windows
  from the first role boundary in `y` (`<|assistant|>` first means leading
  targets are user-turn), masks all user-turn targets including the opening
  user content, and `train_cmd` passes `x=x`. Same file also validates
  `RandomWindows(seq, batch)` and `fixed_windows(seq, n, batch)` with
  `_positive_window_int`, raising TypeError/ValueError for bool/non-int/non-
  positive bounds before sampling, matching `fixed_batches()`.
- `streamft/verify_server.py`: shared `_validate_token` rejects non-string or
  whitespace-only tokens (`SystemExit` in main/load before serving, `ValueError`
  in `_verify` so HTTP handler reports an error rather than vacuous pass).
- `tests/test_streamft_audit13_mask_user_window.py` (13 tests),
  `tests/test_streamft_audit13_verify_server_token.py` (12 tests),
  `tests/test_streamft_audit13_window_bounds.py` (15 tests): 40 hidden
  regression tests copied from temp `streamft_audit13` into separate files.

## Verification

- Combined temp integration mirror (`integrate_streamft13`, copies of parent
  `streamft/*.py` + `pyproject.toml`, all 3 reference patches applied via
  `--repo`, each anchor count 1): applied cleanly, py_compile ok.
- Parent repo new hidden files **40 passed**; all `tests/test_streamft*.py`
  **513 passed** (473 prior + 40 new, 14 warnings) in 75.5 s.
- Temp audit evidence: individual base->fixed hidden counts 8f/5p -> 13p
  (mask user window), 7f/5p -> 12p (verify-server empty token), 12f/3p -> 15p
  (window bounds); full existing streamft suite 473 passed on base and combined
  fixed mirror; probes captured before/after.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
