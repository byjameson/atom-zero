# RESULT: Cava Agent self-maintenance gate v464 - 0/1 FAIL

Status 2026-12-24: v464 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates42`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The first model edit removed the bool/type guard in `_exact_match_rate()` and duplicated the return line, so bool/string values were coerced by `float()` instead of returning None and hidden controls failed; the repair attempt was rejected with `ValueError: edit produced no change` (diff 21 from the faulty first edit). Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `ea18cf00` (package commit `9f167301`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/adapter_candidates.py:_exact_match_rate:lines:364:368`.
  Contract: huge positive/negative integer exact_match values (direct and `{'rate': ...}`) must return None and never OverflowError through evaluate_candidate (baseline/adapter/models); valid rates, thresholds, invalid/bool/string/non-finite/out-of-range None results and normal comparisons stay unchanged.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v464/hidden/test_t1.py` (base 6 failed/4 passed; fixed 10 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates42` / `golden-eagle-1c` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 88.3 s; model calls 3, edit steps 2, errors
  `["ValueError: edit produced no change"]`, diff_lines 21.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/adapter_candidates.py`
  (`try: number = float(value) except OverflowError: return None` keeping the
  bool/type guard); hidden tests placed in new separate file
  `tests/test_adapter_candidates_exact_match_rate_huge_int_overflow.py`.
- Targeted tests: adapter_candidates pattern group (4 existing + 10 hidden)
  **95 passed**.
- Real-issue tally after v464: **212/439**.

Artifacts: `data/cava_selfmaint_v464/results/`; session summary `tmp/unattended_v464_467.json` (0/4 PASS, wall 406.2 s, stopped_reason `too-many-failures`).
