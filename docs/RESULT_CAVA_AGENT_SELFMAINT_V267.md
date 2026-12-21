# RESULT: Cava Agent self-maintenance gate v267 - 0/1

Status 2026-12-22: v267 failed **0/1** in the bounded unattended session on the
live Colab T4 endpoint exposed through a Cloudflare quick tunnel. The model
wrapped each metric conversion in individual `try/except (ValueError,
OverflowError)` blocks that replaced existing ValueError messages with generic
`ValueError("finite")`, regressing hidden from baseline 6 passed / 6 failed to
5 passed / 7 failed; both repairs returned the same body and stayed at 5 passed
/ 7 failed. The real reference fix is applied to the product. No capability
claim follows.

- Base commit: `9b66358d` (package commit `f3660b64`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 6 failed / 6 passed,
  reference hidden 12 passed, selector resolved `(158, 169)` 12 lines, targeted
  `tests/test_drift.py` 44 passed).
- Selector: `--replace-region src/atomzero/drift.py:compare_profiles:lines:158:169`
  (metric/policy conversion block). Contract: `drift.compare_profiles` (and its
  `main` CLI) must convert unrepresentable huge integer metric/policy/threshold
  values into a `ValueError`/CLI input error (return code 2) instead of leaking
  `OverflowError`, while preserving normal comparisons, alerts, huge sample
  counts, and existing nan/inf validation.
- Hidden tests: 12 collected tests in
  `data/cava_selfmaint_v267/hidden/test_t1.py` (huge integer brier/ece/policy/
  threshold ValueError; CLI huge profile error 2; stable/alert/non-finite/huge
  sample/missing policy/CLI identical controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://unlock-cage-ste-reduces.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 287.5 s; wall 303.8 s (run summary 306.0 s); model calls 4,
  edit steps 1, `diff_lines: 81`, errors `[]`.
- Trace: baseline `6 passed, 6 failed`; plan; edit added per-conversion
  `try/except (ValueError, OverflowError): raise ValueError("finite")` blocks
  -> `5 passed / 7 failed` (controls broke due message/behavior change);
  repairs repeated same body -> `5 passed / 7 failed`; final false.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (single try around conversions catching only
  `OverflowError`, plus float conversion of thresholds, raising
  `ValueError("profile metrics must be finite numbers")`) applied to
  `src/atomzero/drift.py`; hidden tests placed in NEW separate file
  `tests/test_drift_huge_int_validation.py`; targeted
  `tests/test_drift.py tests/test_drift_huge_int_validation.py` **56 passed**
  (12 hidden).
- Real-issue tally after v267: **117/245** (v266 117/244, v267 0/1).

Artifacts: `data/cava_selfmaint_v267/results/`.
