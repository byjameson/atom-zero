# RESULT: Cava Agent self-maintenance gate v477 - 0/1 FAIL

Status 2026-12-24: v477 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates45`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit filtered non-numeric scores and split `normalized_entropy` into a local, but did not change the raw `sum(values)` overflow (equal huge finite scores still collapsed to 0.0); the repair attempt was rejected with `ValueError: edit produced no change` (diff_lines 21 from the first edit). Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `d6c853f5` (package commit `a92e5ffe`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/answerability.py:_score_entropy:lines:112:118`.
  Contract: large finite scores must normalize without overflow (equal huge
  scores -> entropy ~1.0; scale invariant); non-finite/malformed scores must
  not crash and stay finite in [0,1]; ordinary/negative/zero/single
  distributions stay unchanged.
- Hidden tests: 12 collected tests in `data/cava_selfmaint_v477/hidden/test_t1.py` (base 6 failed/6 passed; fixed 12 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates45` / `eager-eagle-e4` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 70.6 s (session wall 95.9 s); model calls 3, edit steps 2,
  errors `["ValueError: edit produced no change"]`, diff_lines 21.
- Model diff: `values = [... for score in scores if isinstance(score, (int, float))]`
  and a `normalized_entropy` temporary; raw `sum(values)` still overflows for
  `[1e308, 1e308]` (entropy 0.0).
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/answerability.py`
  (coerce finite scores to 0.0, scale by peak before summing, normalize
  probabilities as before); hidden tests placed in new separate file
  `tests/test_answerability_score_entropy_large_finite_overflow.py`.
- Targeted tests (main, fix sonrası): answerability pattern group (11 existing + hidden)
  **138 passed** (combined audit79 targeted group 386 passed in 39.88s).
- Real-issue tally after v477: **218/452**.

Artifacts: `data/cava_selfmaint_v477/results/`; session summary `tmp/unattended_v476_479.json` (2/4 PASS, wall 384.5 s, stopped_reason `completed`).
