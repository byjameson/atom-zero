# RESULT: Cava Agent self-maintenance gate v470 - 1/1 PASS

Status 2026-12-24: v470 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates43`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit wrapped `limit = int(limit)` in `try/except (OverflowError, ValueError, TypeError)` raising `CuriosityError`, and all 10 hidden tests passed. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `e15a4119` (package commit `4e5a8bfe`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/curiosity.py:curiosity_items:lines:84:84`.
  Contract: invalid/non-finite limit must raise CuriosityError (never OverflowError/plain ValueError/TypeError); valid int, integral float, numeric string, zero/negative limits, filtering and queue=None behavior stay unchanged.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v470/hidden/test_t1.py` (base 5 failed/5 passed; fixed 10 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates43` / `noble-eagle-ec` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 70.1 s; model calls 2, edit steps 1, errors `[]`,
  diff_lines 14.
- Model diff: `try: limit = int(limit) except (OverflowError, ValueError,
  TypeError): raise CuriosityError("Invalid or non-finite limit")` then
  `return items[:max(0, limit)]`.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/curiosity.py`
  (`try/except (TypeError, ValueError, OverflowError)` raising CuriosityError);
  hidden tests placed in new separate file
  `tests/test_curiosity_items_nonfinite_limit_overflow.py`.
- Targeted tests: curiosity pattern group (3 existing + 10 hidden)
  **38 passed**.
- Real-issue tally after v470: **215/445**.

Artifacts: `data/cava_selfmaint_v470/results/`; session summary `tmp/unattended_v468_471.json` (3/4 PASS, wall 433.5 s, stopped_reason `completed`).
