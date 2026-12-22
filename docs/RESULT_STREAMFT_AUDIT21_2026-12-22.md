# RESULT: Streamft audit round 21 integration (2026-12-22)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit - `streamft: domain-distinct corroboration, clean non-string
adapter keys, spiking server request validation`.

## Changes (explicit paths)

- `streamft/spiking_knowledge.py`: `verify()` counts independent supporting
  domains (set of domains) rather than multiple documents on the same domain,
  so same-domain duplicate supporters no longer satisfy `min_support=2/3`;
  distinct-domain controls and untrusted/negation behavior unchanged.
- `streamft/checkpoint.py`: `inspect_checkpoint()` and helpers
  (`_target_problems`, `_base_geometry_problems`, `_adapter_differences` and
  disk-adapter block) handle non-string adapter keys cleanly (report
  `"adapter tensor names must be strings"` error/warning instead of raising
  `AttributeError`/`TypeError`), so `doctor --checkpoint` exits nonzero without
  traceback.
- `streamft/spiking_server.py`: `Handler.do_POST()` bounds `Content-Length`
  (-negative or >1,000,000 rejected), requires JSON object, validates
  message list/roles/contents, string prompt, non-bool integer max tokens and
  `top_k`, non-bool numeric temperature/repetition_penalty with HTTP 400
  without calling `generate`, preserving clamping/auth/404 behavior.
- New separate hidden test files:
  `tests/test_streamft_audit21_knowledge_duplicate_domain.py` (12),
  `tests/test_streamft_audit21_checkpoint_nonstring_adapter_keys.py` (14),
  `tests/test_streamft_audit21_spiking_server_request_validation.py` (15) - 41
  tests copied from temp `streamft_audit21`.

## Verification

- Combined temp integration mirror (`integrate_streamft21`, copies of parent
  `streamft/*.py` + `pyproject.toml`, all 3 reference patches applied via
  `--repo`, each anchor count 1): applied cleanly, `py_compile` ok.
- Parent repo new hidden files **41 passed**; all `tests/test_streamft*.py`
  **802 passed, 14 warnings** (761 prior + 41 new) in 114.3 s.
- Audit evidence: base->fixed hidden counts 6f/6p->12p (domain corroboration),
  10f/4p->14p (non-string adapter keys), 10f/5p->15p (spiking server requests);
  targeted 64/101/30 passed on base and fixed mirrors; full existing suite 761
  passed on base and fixed_all; probes captured before/after.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
