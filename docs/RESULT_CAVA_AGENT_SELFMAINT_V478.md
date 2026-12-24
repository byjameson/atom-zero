# RESULT: Cava Agent self-maintenance gate v478 - 0/1 FAIL

Status 2026-12-24: v478 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates45`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit added an empty-batch check and a finite/numeric `all(...)` guard, but an empty inner embedding vector `[[]]` passes (`all(())` is True), so the contract requiring ModerationModelError for empty vectors failed; the repair attempt was rejected with `ValueError: edit produced no change` (diff_lines 20 from the first edit). Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `d6c853f5` (package commit `a92e5ffe`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/ml_safety.py:ModerationHead._embed:lines:70:73`.
  Contract: non-finite, empty, non-numeric or missing embedding vectors must
  raise ModerationModelError; HybridSafetyFilter/check and build_safety_filter
  must fall back to the exact rule filter; finite vectors (incl. tolist),
  score and rule priority stay unchanged.
- Hidden tests: 13 collected tests in `data/cava_selfmaint_v478/hidden/test_t1.py` (base 8 failed/5 passed; fixed 13 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates45` / `eager-eagle-e4` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 75.7 s (session wall 100.7 s); model calls 4, edit steps 2,
  errors `["ValueError: edit produced no change"]`, diff_lines 20.
- Model diff: wrapped `self._encoder.embed([str(text)])`, raised on empty
  batch, checked `all(isinstance(x, (int, float)) and not math.isnan(x) and
  not math.isinf(x) for x in vector)`; empty inner vector still returns `[]`
  instead of raising.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/ml_safety.py`
  (catch conversion errors as ModerationModelError; reject empty or non-finite
  values); hidden tests placed in new separate file
  `tests/test_ml_safety_moderation_embed_nonfinite_validation.py`.
- Targeted tests (main, fix sonrası): ml_safety pattern group (2 existing + hidden)
  **33 passed** (combined audit79 targeted group 386 passed in 39.88s).
- Real-issue tally after v478: **218/453**.

Artifacts: `data/cava_selfmaint_v478/results/`; session summary `tmp/unattended_v476_479.json` (2/4 PASS, wall 384.5 s, stopped_reason `completed`).
