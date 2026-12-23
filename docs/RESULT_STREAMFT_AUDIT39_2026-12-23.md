# RESULT: Streamft audit round 39 integration (2026-12-23)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit: `ad693cb` (`streamft: audit 39 fixes (warm-start per-target
alpha, generate eval mode restore, warm-start sidecar targets validation)`).

## Changes (explicit paths)

- `streamft/easy.py`: `cpu_main` warm-start/resume now derives per-target
  `alpha_attn`/`alpha_mlp` from checkpoint metadata via `lora._meta_alpha`
  (shared `alpha` fallback) and passes both to `apply_lora`, instead of using
  one shared alpha for both groups (which broke resume from adapters with
  `alpha_attn=4, alpha_mlp=8` with a scaling-mismatch `SystemExit`). Fresh runs
  and shared-alpha checkpoints are unchanged.
- `streamft/spiking.py`: `generate` saves `was_training = model.training`,
  sets `model.eval()`, wraps encoding/validation/stepping/sampling/decoding in
  `try/finally`, and restores `model.train(was_training)`, so sampling from a
  training model no longer leaves eval mode/dropout disabled on normal or
  exception paths; eval-mode models stay in eval.
- `streamft/checkpoint.py`: `inspect_checkpoint` validates `adapter_config.json`
  `targets` for adapter-only warm starts too (the check moved outside the
  `if payload is not None:` block), warning on mismatched/unknown targets as
  documented.
- New separate hidden test files:
  `tests/test_streamft_audit39_easy_cpu_resume_alpha.py` (8),
  `tests/test_streamft_audit39_spiking_generate_eval_mode.py` (10),
  `tests/test_streamft_audit39_checkpoint_warm_start_sidecar.py` (11) - 29 tests
  copied from temp `streamft_audit39`.

## Verification

- Reference patches applied directly to parent
  `streamft/{easy,spiking,checkpoint}.py` (anchor counts 1), `py_compile` ok.
- New hidden tests **29 passed** in 17.60 s.
- Full existing streamft suite on the audit fixed mirror: **1430 passed, 14
  warnings** in 133.88 s. Parent full streamft suite after integration:
  **1459 passed, 14 warnings in 164.27 s** (`streamft39_full.log` in parent
  repo) (1430 prior + 29 new).
- Audit evidence: base->fixed hidden counts 5f/3p->8p (easy cpu resume alpha),
  7f/3p->10p (spiking generate eval mode), 6f/5p->11p (checkpoint warm-start
  sidecar targets); targeted existing tests 61/139/219 passed on base and
  fixed mirrors; fresh patch apply matches fixed; probes DEFECT_PRESENT ->
  FIXED.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
