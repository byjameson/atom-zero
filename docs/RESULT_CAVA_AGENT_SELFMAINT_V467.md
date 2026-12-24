# RESULT: Cava Agent self-maintenance gate v467 - 0/1 FAIL

Status 2026-12-24: v467 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates42`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit referenced `Decimal` inside `_money()` although `Decimal` is imported only locally inside `_amount()` (NameError at runtime), and removed the integral int/float formatting path so normal integral values formatted as `$1250.00` instead of `$1250`; hidden controls failed and the repair attempt was rejected with `ValueError: shape check failed: final return/raise removed` (diff 18 from the faulty first edit). Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `ea18cf00` (package commit `9f167301`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/numeric_router.py:_money:lines:91:93`.
  Contract: huge integral Decimal amounts (including trailing .00) must format directly without the digit limit and route_numeric must return the exact budget answer; normal int/float/Decimal formatting, budget/time routes, 400-digit amounts and unhandled inputs stay unchanged.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v467/hidden/test_t1.py` (base 6 failed/4 passed; fixed 10 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates42` / `golden-eagle-1c` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 71.6 s; model calls 4, edit steps 1, errors
  `["ValueError: shape check failed: final return/raise removed"]`,
  diff_lines 18.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/numeric_router.py`
  (`to_integral_value` branch formatting integral Decimals with
  `format(value, '.0f')`, preserving int/float path and `"${:.2f}"` for
  non-integral values); hidden tests placed in new separate file
  `tests/test_numeric_router_money_huge_amount_digit_limit.py`.
- Targeted tests: numeric_router group (3 existing + 10 hidden) **49 passed**.
- Real-issue tally after v467: **212/442**.

Artifacts: `data/cava_selfmaint_v467/results/`; session summary `tmp/unattended_v464_467.json` (0/4 PASS, wall 406.2 s, stopped_reason `too-many-failures`).
