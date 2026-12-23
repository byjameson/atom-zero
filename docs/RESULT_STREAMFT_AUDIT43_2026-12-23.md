# RESULT: Streamft audit round 43 integration (2026-12-23)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit: `264a675` (`streamft: audit 43 fixes (checkpoint nonfinite
fields, lm_resume bytes overflow, autotune config validation)`).

## Changes (explicit paths)

- `streamft/checkpoint.py`: `inspect_checkpoint()` and
  `_base_geometry_problems()` add `OverflowError` to their numeric
  `int()` conversion except tuples (14 Type/Value tuples plus the head-dim
  ZeroDivisionError tuple), so non-finite checkpoint values from JSON `1e400`
  or torch payloads (`inf`/`-inf`) are recorded as report errors/warnings
  instead of escaping raw. The inspector keeps its "never raises for a bad
  checkpoint" contract.
- `streamft/lm_resume.py`: `validate_sft_resume()` adds `OverflowError` to the
  byte-count conversion except tuple, turning non-finite saved/current `bytes`
  into the existing contextual `ValueError` instead of leaking
  `OverflowError`.
- `streamft/autotune.py`: `plan_for()` now parses/validates `config.json`
  before scanning the checkpoint. It must be a readable UTF-8 JSON object;
  malformed JSON errors include the file path; missing `hidden_size`/
  `vocab_size` keep defaults 4096/152064; present values must be positive
  non-bool integers (null, bool, string, float, list/dict, non-finite and
  non-positive are rejected with `ValueError` naming the field). Explicit
  `hidden=`/`vocab=` overrides do not bypass config validation.
- New separate hidden test files (copied from temp `streamft_audit43`):
  `tests/test_streamft_audit43_checkpoint_nonfinite_fields.py` (17 tests),
  `tests/test_streamft_audit43_lm_resume_nonfinite_bytes.py` (12 tests),
  `tests/test_streamft_audit43_autotune_config_validation.py` (14 tests) -
  43 tests total.

## Verification

- Reference patches applied to `streamft_audit43/fixed` and then to parent
  `streamft/{checkpoint,lm_resume,autotune}.py`; `py_compile` ok on both.
- Hidden tests base -> fixed mirror: 12 failed/5 passed -> 17 passed
  (checkpoint), 5 failed/7 passed -> 12 passed (lm_resume), 8 failed/6 passed
  -> 14 passed (autotune). Total base 25 failed/18 passed -> fixed **43 passed**.
- Probes on mirrors: 12/12 `DEFECT_PRESENT` on base -> 12/12 `FIXED` on fixed
  (5 autotune config probes, 2 lm_resume non-finite bytes probes, 5 checkpoint
  non-finite field probes).
- Fresh patch apply from base mirrors `fixed` exactly (175 files equal; base
  vs fixed differs only in the 3 target modules).
- Targeted existing tests on base and fixed mirrors: **430 passed** both
  (39 targeted test files, 14 warnings).
- Parent hidden tests after integration: **43 passed in 8.43 s**.
- Full streamft suite on parent after integration: **1608 passed, 14 warnings
  in 144.65 s** (`streamft43_full.log` in parent repo) (1565 prior + 43 new).
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
