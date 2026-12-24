# RESULT: Cava Agent self-maintenance gate v466 - 0/1 FAIL

Status 2026-12-24: v466 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates42`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). Both model edit attempts were rejected with `ValueError: shape check failed: final return/raise removed`, so no diff was produced (`diff_lines 0`) and the hidden tests were never reached. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `ea18cf00` (package commit `9f167301`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/improvement.py:_read_json:lines:975:977`.
  Contract: deeply nested JSON (file/stdin) must raise ValueError and CLI exit 2 with an `error:` message and never RecursionError; valid/BOM/moderate-depth JSON, empty/malformed JSON and missing files stay unchanged.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v466/hidden/test_t1.py` (base 5 failed/5 passed; fixed 10 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates42` / `golden-eagle-1c` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 63.6 s; model calls 3, edit steps 2, errors
  `["ValueError: shape check failed: final return/raise removed", "ValueError: shape check failed: final return/raise removed"]`,
  diff_lines 0.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/improvement.py`
  (`try: return json.loads(raw) except RecursionError as exc: raise ValueError(
  f"JSON input is nested too deeply: {path}") from exc`); hidden tests placed
  in new separate file
  `tests/test_improvement_read_json_deep_json_recursion.py`.
- Targeted tests: improvement group (4 existing + 10 hidden) **193 passed**.
- Real-issue tally after v466: **212/441**.

Artifacts: `data/cava_selfmaint_v466/results/`; session summary `tmp/unattended_v464_467.json` (0/4 PASS, wall 406.2 s, stopped_reason `too-many-failures`).
