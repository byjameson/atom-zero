# RESULT: Streamft audit round 25 integration (2026-12-22)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit - `streamft: reject non-global public URLs, mixture replay
fraction bounds, generate max_new tokens validation`.

## Changes (explicit paths)

- `streamft/spiking_knowledge.py`: `_public_url()` rejects any address where
  `ip.is_global` is false (including RFC 6598 CGNAT `100.64.0.0/10`),
  covering `fetch_url()` and `_SafeRedirectHandler.redirect_request()` before
  any socket/HTTP open; public addresses unchanged.
- `streamft/spiking_ingest.py`: `MixtureWindows.__init__()` validates replay
  fraction bounds (finite value in valid range) with clean errors instead of
  accepting invalid mixtures; valid replay sampling unchanged.
- `streamft/spiking.py`: `generate()` validates `max_new_tokens` as a positive
  non-bool integer within supported bounds, raising clean errors instead of
  silently coerced/invalid generation; valid generation unchanged.
- New separate hidden test files:
  `tests/test_streamft_audit25_ingest_mixture_replay_fraction.py` (14),
  `tests/test_streamft_audit25_spiking_generate_max_new_tokens.py` (14),
  `tests/test_streamft_audit25_knowledge_public_url_cgnat.py` (13) - 41 tests
  copied from temp `streamft_audit25`.

## Verification

- Combined temp integration mirror (`integrate_streamft25`, copies of parent
  `streamft/*.py` + `pyproject.toml`, all 3 reference patches applied via
  `--repo`, each anchor count 1): applied cleanly, `py_compile` ok.
- Parent repo new hidden files **41 passed**; all `tests/test_streamft*.py`
  **956 passed, 14 warnings** (915 prior + 41 new) in 108.2 s.
- Audit evidence: base->fixed hidden counts 6f/7p->13p (CGNAT URL),
  9f/5p->14p (mixture replay fraction), 7f/7p->14p (generate max_new_tokens);
  targeted 78/131/61 passed on base and fixed mirrors; full existing suite 915
  passed on base and fixed_all; probes captured before/after.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
