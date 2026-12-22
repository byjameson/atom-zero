# RESULT: Streamft audit round 23 integration (2026-12-22)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit - `streamft: warm-start base geometry, unique ingest versions,
all-masked train guard`.

## Changes (explicit paths)

- `streamft/checkpoint.py`: `inspect_checkpoint()` validates disk/warm-start
  adapter (`disk_state`) base geometry against `base_model` when there is no
  embedded adapter payload, populating `base_model`/warnings/errors like the
  embedded path; mismatched `--model` now reports `ok=False` and doctor exits
  nonzero.
- `streamft/spiking_ingest.py`: `next_version()` counts existing versions,
  rejected checkpoints and registry version entries when allocating the next
  version so rejected retries never overwrite earlier rejected checkpoints or
  duplicate versions in `registry.json`.
- `streamft/spiking_cli.py`: `train_cmd()` detects all-masked batches
  (`(y != -100).any()` false), records zero loss and skips backward/optimizer
  step so `--mask-user` all-user windows no longer produce NaN loss or weight
  decay mutations; valid masked windows still train.
- New separate hidden test files:
  `tests/test_streamft_audit23_checkpoint_warm_start_base_geometry.py` (12),
  `tests/test_streamft_audit23_ingest_rejected_version_reuse.py` (11),
  `tests/test_streamft_audit23_spiking_train_all_masked_nan.py` (9) - 32 tests
  copied from temp `streamft_audit23`.

## Verification

- Combined temp integration mirror (`integrate_streamft23`, copies of parent
  `streamft/*.py` + `pyproject.toml`, all 3 reference patches applied via
  `--repo`, each anchor count 1): applied cleanly, `py_compile` ok.
- Parent repo new hidden files **32 passed**; all `tests/test_streamft*.py`
  **871 passed, 14 warnings** (839 prior + 32 new) in 96.8 s.
- Honest note: the first full-suite run after integration had one transient
  control failure (`test_streamft_audit22_verify_server_request_validation.py::
  test_control_unknown_path_returns_404_without_verify`) under concurrent load;
  the test passed alone and the full 871-test rerun passed (audit 23 had also
  reported full existing suite green on base/fixed_all). No streamft files
  related to that test were changed by audit 23 fixes.
- Audit evidence: base->fixed hidden counts 6f/5p->11p (ingest versions),
  7f/5p->12p (warm-start base geometry), 5f/4p->9p (all-masked train NaN);
  full existing suite passed on base and fixed_all; probes captured
  before/after.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
