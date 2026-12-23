# RESULT: Streamft audit round 44 integration (2026-12-23)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit: `d483636` (`streamft: audit 44 fixes (serve nonfinite
max_tokens, verify triggers file errors, adapter sidecar decoding)`).

## Changes (explicit paths)

- `streamft/serve.py`: `Handler.do_POST` wraps `int(max_tokens)` in
  `try/except (OverflowError, ValueError)` and raises
  `ValueError("max_tokens must be a finite integer")`, so non-finite JSON
  numbers (`1e400`, `-1e400`, `Infinity`, `-Infinity`) return HTTP 400 instead
  of falling into the generic 500 handler; finite coercion/clamping
  (floats, numeric strings, clamping to 1..256) and valid requests stay
  unchanged.
- `streamft/verify.py`: `_triggers()` catches `(OSError, ValueError)` around
  reading/parsing the triggers file, so invalid UTF-8 bytes
  (`UnicodeDecodeError`) and plain `ValueError` from `json.loads` on oversized
  integer literals exit cleanly through `SystemExit` naming the file, like
  JSON syntax errors; valid list/object trigger files and existing schema
  checks stay unchanged.
- `streamft/adapter.py`: `load_adapter_with_config()` catches
  `(OSError, ValueError)` around the sibling `adapter_config.json`, so
  invalid UTF-8 and oversized-int JSON sidecars are ignored like malformed
  JSON syntax; embedded metadata precedence and valid sidecar merging stay
  unchanged.
- New separate hidden test files (copied from temp `streamft_audit44`):
  `tests/test_streamft_audit44_serve_max_tokens_nonfinite.py` (12 tests),
  `tests/test_streamft_audit44_verify_triggers_file_errors.py` (13 tests),
  `tests/test_streamft_audit44_adapter_sidecar_encoding.py` (12 tests) -
  37 tests total.

## Verification

- Reference patches applied to `streamft_audit44/fixed` and then to parent
  `streamft/{serve,verify,adapter}.py`; `py_compile` ok on both.
- Hidden tests base -> fixed mirror: 7 failed/5 passed -> 12 passed (serve),
  6 failed/7 passed -> 13 passed (verify), 6 failed/6 passed -> 12 passed
  (adapter). Total base 19 failed/18 passed -> fixed **37 passed**.
- Probes on mirrors: 3/3 `DEFECT_PRESENT` on base -> 3/3 `FIXED` on fixed
  (`serve` raw `1e400` status 500 -> 400; `verify` invalid UTF-8/huge-int
  triggers file raw UnicodeDecodeError/ValueError -> SystemExit; `adapter`
  invalid UTF-8 sidecar UnicodeDecodeError -> embedded meta returned).
- Fresh patch apply from base mirrors `fixed` exactly (28 streamft `.py` files
  equal; base vs fixed differs only in the 3 target modules).
- Targeted existing tests on base and fixed mirrors: **188 passed** both
  (40 serve, 56 verify, 92 adapter groups; 14 warnings). First combined run on
  fixed hit the known transient `ConnectionAbortedError` in
  `test_streamft_audit22_verify_server_request_validation.py::test_control_unknown_path_returns_404_without_verify`
  under load; clean rerun 188 passed.
- Parent hidden tests after integration: **37 passed in 15.00 s**.
- Full streamft suite on parent after integration: **1645 passed, 14 warnings
  in 206.83 s** (`streamft44_full.log` in parent repo) (1608 prior + 37 new).
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
