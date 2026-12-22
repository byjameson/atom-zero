# RESULT: Streamft audit round 7 integration (2026-12-22)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit `04d090d` - `streamft: validate should_accept thresholds,
parse_pair JSON extraction, base geometry problems`. Changes:

- `streamft/spiking_ingest.py`: `should_accept` validates `max_old_regression`
  (finite non-bool real >= 0) and `min_new_gain` (finite non-bool real in
  [0,1]) up front (`TypeError`/`ValueError` instead of NaN/inf/negative/bool
  thresholds flipping the acceptance gate).
- `streamft/easy.py`: `parse_pair` extracts the first embedded JSON object with
  `json.JSONDecoder.raw_decode` (no greedy `\{.*\}` across later braces) and
  requires `instruction`/`response` to be JSON strings (no `str()` coercion),
  returning `None` otherwise.
- `streamft/checkpoint.py`: `_base_geometry_problems` never raises on malformed
  base configs; non-mapping base and non-integer/bool/non-positive
  `hidden_size`/`intermediate_size`/`num_hidden_layers` are returned as problem
  strings so `inspect_checkpoint`/`doctor` does not crash.
- `tests/test_streamft_audit7_should_accept.py` (15 tests),
  `tests/test_streamft_audit7_parse_pair.py` (15 tests),
  `tests/test_streamft_audit7_base_geometry.py` (13 tests): 43 hidden regression
  tests copied from temp `streamft_audit7` into separate files.

## Verification

- Temp audit (temp-only mirrors): base hidden `9f/6p`, `8f/7p`, `8f/5p`; fixed
  hidden `15p`, `15p`, `13p`; existing streamft suite 276 passed on base and
  each fixed mirror.
- Parent repo after temp-integration mirror copy + tests: new hidden files
  **43 passed**; all `tests/test_streamft*.py` **319 passed** (276 prior + 43
  new, 14 warnings).
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files
  staged. No capability/ASI claim; maintenance correctness work.
