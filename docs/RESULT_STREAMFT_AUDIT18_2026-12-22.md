# RESULT: Streamft audit round 18 integration (2026-12-22)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit - `streamft: weights_only adapter load, non-mapping RNG restore,
SFT resume fingerprint validation`.

## Changes (explicit paths)

- `streamft/lora.py`: `apply_adapter()` loads `adapter.pt` with
  `torch.load(..., weights_only=True)` (restricted unpickler), preventing
  arbitrary pickled callable execution while valid `{"lora": ..., "config":
  ...}` adapter files keep loading.
- `streamft/checkpoint.py`: `restore_rng(state)` now no-ops for any non-dict or
  empty RNG payload (`if not isinstance(state, dict) or not state: return`),
  matching `inspect_checkpoint()`'s "no RNG state" resumable warning and
  avoiding `AttributeError`/`TypeError` crashes on list/str/tuple/int RNG fields.
- `streamft/lm_resume.py`: `validate_sft_resume(config, fingerprint, dataset)`
  rejects truthy non-mapping config/fingerprint and non-int/bool saved `bytes`
  metadata with clean validation errors instead of leaking `TypeError` or
  silently accepting malformed metadata.
- New separate hidden test files:
  `tests/test_streamft_audit18_apply_adapter_weights_only.py` (11),
  `tests/test_streamft_audit18_restore_rng_nonmapping.py` (11),
  `tests/test_streamft_audit18_sft_resume_fingerprint.py` (12) - 34 tests
  copied from temp `streamft_audit18`.

## Verification

- Combined temp integration mirror (`integrate_streamft18`, copies of parent
  `streamft/*.py` + `pyproject.toml`, all 3 reference patches applied via
  `--repo`, each anchor count 1): applied cleanly, `py_compile` ok.
- Parent repo new hidden files **34 passed**; all `tests/test_streamft*.py`
  **685 passed, 14 warnings** (651 prior + 34 new) in 73.6 s.
- Audit evidence: base->fixed hidden counts 5f/6p->11p (apply_adapter pickle),
  6f/5p->11p (restore_rng non-mapping), 5f/7p->12p (SFT resume fingerprint);
  targeted 48/43/33 passed on base and fixed mirrors; full existing suite 651
  passed on base and fixed_all; probes captured before/after.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
