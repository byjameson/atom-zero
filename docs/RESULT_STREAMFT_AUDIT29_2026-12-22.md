# RESULT: Streamft audit round 29 integration (2026-12-22)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit - `streamft: explicit head_dim arithmetic, sampler RNG
validation, file resume save path`.

## Changes (explicit paths)

- `streamft/fit.py`: `kv_cache_gb()` and `model_math()` use explicit
  `config.json` `head_dim` when present (positive non-bool int validation,
  fallback `hidden_size // num_attention_heads` otherwise), fixing attention
  projection sizes/parameter counts and KV cache estimates while preserving
  no-`head_dim` arithmetic.
- `streamft/lm_resume.py` + `streamft/checkpoint.py`: checkpoint
  `extra.sampler_rng` validated as a proper torch generator state via a fresh
  `torch.Generator().set_state`; `inspect_checkpoint` reports malformed RNG as
  an error and `train_lm_shard` raises clean `ValueError` naming `sampler_rng`
  before replay/stepping; valid/missing state behavior unchanged.
- `streamft/easy.py` + `streamft/cli.py`: implicit `--save` when `--resume`
  points at an explicit checkpoint/adapter file now normalizes via
  `checkpoint_dir(...)` to the parent checkpoint directory instead of using the
  file path as save target; explicit `--save` and directory resumes unchanged.
- New separate hidden test files:
  `tests/test_streamft_audit29_fit_explicit_head_dim.py` (10),
  `tests/test_streamft_audit29_lm_sampler_rng_validation.py` (15),
  `tests/test_streamft_audit29_resume_file_save_path.py` (9) - 34 tests copied
  from temp `streamft_audit29`.

## Verification

- Temp mirror (`integrate_streamft29`, copies of parent `streamft/*.py` +
  `pyproject.toml`, all 3 reference patches applied via `--repo`, anchors 1):
  applied cleanly, `py_compile` ok.
- Parent repo new hidden files **34 passed**; all `tests/test_streamft*.py`
  **1109 passed, 14 warnings** (1075 prior + 34 new) in 110.6 s.
- Audit evidence: base->fixed hidden counts 8f/2p->10p (head_dim),
  10f/5p->15p (sampler RNG), 5f/4p->9p (resume save path); targeted
  23/50/17 passed on base/fixed mirrors; full existing suite 1075 passed on
  fixed mirror; probes captured before/after.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
