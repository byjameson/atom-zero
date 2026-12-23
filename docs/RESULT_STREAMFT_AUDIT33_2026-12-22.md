# RESULT: Streamft audit round 33 integration (2026-12-23)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit: `streamft: per-target alpha validation, signed number claims,
repetition_rate n validation` (parent HEAD after `eef7dd7`).

## Changes (explicit paths)

- `streamft/checkpoint.py`: `apply_checkpoint_adapter()` validates each
  `LoRALinear` against its own group alpha (`alpha_attn` for attention,
  `alpha_mlp` for MLP) using metadata rollback/fallback, so matching
  per-target checkpoints resume successfully and wrong MLP scaling is
  rejected before loading state.
- `streamft/spiking_knowledge.py`: numeric claim extraction preserves a
  leading minus sign for `-5` vs `5` conflict detection and equivalent
  negative spellings while not turning hyphenated ranges into negative
  endpoints.
- `streamft/evals.py`: `repetition_rate()` validates `n` as a positive
  non-bool integer instead of returning bogus rates for `n<=0` or coercing
  bools.
- New separate hidden test files:
  `tests/test_streamft_audit33_checkpoint_per_target_alpha_scaling.py` (13),
  `tests/test_streamft_audit33_knowledge_signed_number_conflict.py` (11),
  `tests/test_streamft_audit33_evals_repetition_rate_bad_n.py` (12) - 36
  tests copied from temp `streamft_audit33`.

## Verification

- Temp mirror (`integrate_streamft33`, copies of parent `streamft/*.py` +
  metadata + existing streamft tests, all 3 reference patches applied via
  `--repo`, anchors 1): applied cleanly, `py_compile` ok.
- Parent repo new hidden files **36 passed** in 9.42 s; all
  `tests/test_streamft*.py` **1255 passed, 14 warnings** in 154.08 s
  (1219 prior + 36 new).
- Audit evidence: base->fixed hidden counts 8f/5p->13p (per-target alpha),
  5f/6p->11p (signed number claims), 6f/6p->12p (repetition_rate n);
  targeted 251 passed on base and fixed mirrors; fixed mirror full existing
  suite 1219 passed; probes captured before/after.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
