# RESULT: Streamft audit round 22 integration (2026-12-22)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit - `streamft: verify server request validation, LoRA extra-key
targets, optimizer state validation`.

## Changes (explicit paths)

- `streamft/verify_server.py`: `Handler.do_POST()` bounds `Content-Length`
  (negative/oversized rejected), requires JSON object with valid string
  prompt, returns HTTP 400 for malformed requests without calling `_verify`,
  preserving auth/404/valid behavior.
- `streamft/lora.py`: `adapter_geometry()`/`apply_adapter_state()` no longer
  misclassify attention-only adapters when extra keys look like MLP keys;
  target classification uses actual expected key patterns, preserving valid
  LoRA configurations.
- `streamft/checkpoint.py`: `load_optimizer()` validates optimizer payload/
  state mappings and tensor structures with clean `ValueError` instead of
  leaking `AttributeError`/`TypeError` on malformed checkpoints.
- New separate hidden test files:
  `tests/test_streamft_audit22_verify_server_request_validation.py` (13),
  `tests/test_streamft_audit22_lora_extra_mlp_keys.py` (12),
  `tests/test_streamft_audit22_checkpoint_optimizer_state.py` (12) - 37 tests
  copied from temp `streamft_audit22`.

## Verification

- Combined temp integration mirror (`integrate_streamft22`, copies of parent
  `streamft/*.py` + `pyproject.toml`, all 3 reference patches applied via
  `--repo`, each anchor count 1): applied cleanly, `py_compile` ok.
- Parent repo new hidden files **37 passed**; all `tests/test_streamft*.py`
  **839 passed, 14 warnings** (802 prior + 37 new) in 100.1 s.
- Audit evidence: base->fixed hidden counts 6f/7p->13p (verify_server),
  6f/6p->12p (LoRA extra-key geometry), 7f/5p->12p (optimizer state);
  targeted 31/66/100 passed on base and fixed mirrors; full existing suite 802
  passed on base and fixed_all; probes captured before/after.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
