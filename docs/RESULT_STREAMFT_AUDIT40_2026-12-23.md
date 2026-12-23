# RESULT: Streamft audit round 40 integration (2026-12-23)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit: `6bc70fc` (`streamft: audit 40 fixes (fingerprint head_dim, cpu
save per-target alpha, rng unknown-only validation)`).

## Changes (explicit paths)

- `streamft/fit.py`: `model_fingerprint()` now includes effective `head_dim`
  (explicit positive non-bool int validated with `ValueError` naming
  `head_dim`, else `hidden // max(heads, 1)`) as the 8th fingerprint field and
  the four `MEASURED` arch tuples carry trailing `128`, so configs with an
  explicit different `head_dim` no longer inherit the Qwen2.5-3B measured row.
- `streamft/easy.py`: CPU checkpoint save path (`cpu_checkpoint_config()` /
  `save_cpu_checkpoint()` / `cpu_main.save()`) persists per-target
  `alpha_attn`/`alpha_mlp` from the model's adapter metadata instead of the
  single shared `alpha`, so a second warm-start/resume rebuilds MLP with the
  correct scaling; shared-alpha/fresh behavior unchanged.
- `streamft/checkpoint.py`: `_rng_state_problems()` rejects a non-empty RNG
  mapping that contains neither `torch` nor `python` (e.g. `{"bogus": 1}`,
  `{"cuda": []}`), so `inspect_checkpoint`/`doctor` report the problem and
  `resumable=False` instead of accepting an RNG state that restores nothing.
- New separate hidden test files:
  `tests/test_streamft_audit40_fit_fingerprint_head_dim.py` (12),
  `tests/test_streamft_audit40_easy_cpu_save_alpha.py` (11),
  `tests/test_streamft_audit40_checkpoint_rng_unknown_only.py` (13) - 36 tests
  copied from temp `streamft_audit40`.

## Verification

- Reference patches applied directly to parent
  `streamft/{fit,easy,checkpoint}.py` (anchors apply cleanly), `py_compile` ok.
- New hidden tests **36 passed** in 12.72 s.
- Full existing streamft suite on the audit fixed mirror: **1459 passed, 14
  warnings** in 119.63 s. Parent full streamft suite after integration:
  **1495 passed, 14 warnings in 136.93 s** (`streamft40_full.log` in parent
  repo) (1459 prior + 36 new).
- Audit evidence: base->fixed hidden counts 8f/4p->12p (fit fingerprint head_dim),
  7f/4p->11p (easy cpu save per-target alpha), 4f/9p->13p (checkpoint rng
  unknown-only); targeted existing tests 49/100/303 passed on base and fixed
  mirrors; fresh patch apply matches fixed; probes DEFECT_PRESENT -> FIXED.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
