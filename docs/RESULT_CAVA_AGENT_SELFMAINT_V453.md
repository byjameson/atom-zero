# RESULT: Cava Agent self-maintenance gate v453 - 0/1 FAIL

Status 2026-12-24: v453 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates39`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). Both edit attempts were rejected with `ValueError: empty region block` (the model produced no usable region body), so no diff was produced (`diff_lines 0`) and the hidden tests were never reached. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `e35e92f3` (package commit `7433f1f4`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/adapter_candidates.py:_number:lines:347:352`.
  Contract: huge positive/negative integer metrics must raise the documented `ValueError` ('must be finite and non-negative') so `evaluate_candidate()` returns the invalid result with an `invalid_comparison` reason; normal numbers, non-finite/negative/bool/type rejections and valid comparisons stay unchanged.
- Hidden tests: 12 collected tests in `data/cava_selfmaint_v453/hidden/test_t1.py` (base 7 failed/5 passed; fixed 12 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates39` / `golden-matrix-51` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 121.4 s; model calls 3, edit steps 2, errors
  `["ValueError: empty region block", "ValueError: empty region block"]`,
  diff_lines 0.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/adapter_candidates.py`
  (`try: number = float(value) except OverflowError as exc: raise ValueError(
  f"{name} must be finite and non-negative") from exc`); hidden tests placed
  in new separate file
  `tests/test_adapter_candidates_number_huge_metric_overflow.py`.
- Targeted tests: adapter_candidates pattern group (3 existing + 12 hidden)
  **85 passed**.
- Real-issue tally after v453: **205/428**.

Artifacts: `data/cava_selfmaint_v453/results/`; session summary `tmp/unattended_v452_455.json` (2/4 PASS, wall 427.9 s, stopped_reason `completed`).
