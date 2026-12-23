# RESULT: Streamft audit round 35 integration (2026-12-23)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit: `eb9ec4b` (`streamft: audit 35 fixes ...`).

## Changes (explicit paths)

- `streamft/spiking.py`: `evaluate_bpb` and `fisher_importance` now save
  `was_training = model.training`, wrap evaluation in `try/finally`, and
  restore `model.train(was_training)` on both normal and exception paths so
  periodic evaluation no longer silently disables dropout during training.
- `streamft/serve.py`: `Handler.do_POST` validates `temperature` and `top_p`
  as finite non-bool numbers in range (`temperature >= 0`, `0 < top_p <= 1`)
  before generation; invalid values return HTTP 400 without calling
  `model.generate`, preserving defaults and zero-temperature behavior.
- `streamft/spiking_grow.py`: `grow_width` validates `dim` as a positive
  non-bool integer (TypeError for bool/non-int, ValueError for <=0) before
  comparing against the current width or constructing a model.
- New separate hidden test files:
  `tests/test_streamft_audit35_spiking_eval_mode_leak.py` (9),
  `tests/test_streamft_audit35_serve_sampling_validation.py` (11),
  `tests/test_streamft_audit35_grow_width_dim_validation.py` (11) - 31 tests
  copied from temp `streamft_audit35`.

## Verification

- Temp mirror (`integrate_streamft35`, copies of parent `streamft/*.py`,
  all 3 reference patches applied via `--repo`, anchors 1): applied cleanly,
  `py_compile` ok, resulting hashes match fixed mirror.
- Parent repo new hidden files **31 passed** in 13.25 s; all 121
  `tests/test_streamft*.py` **1316 passed, 14 warnings** in 133.51 s
  (1285 prior + 31 new).
- Audit evidence: base->fixed hidden counts 6f/3p->9p (eval mode leak),
  6f/5p->11p (serve sampling validation), 7f/4p->11p (grow_width dim);
  targeted existing tests 156 passed on base and fixed mirrors; fixed mirror
  full existing suite 1285 passed; fresh patch apply ok; probes captured.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
