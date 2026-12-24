# RESULT: Cava Agent self-maintenance gate v451 - 0/1 FAIL

Status 2026-12-24: v451 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates38`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). Both edit attempts were rejected with `ValueError: empty region block` (the model produced no usable region body), so no diff was produced (`diff_lines 0`) and the hidden tests were never reached. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `72466c59` (package commit `2d8e0197`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/self_code_diff.py:_load:lines:151:156`.
  Contract: deep JSON recursion, invalid UTF-8 and JSON int-limit `ValueError` must raise `ValueError('could not read ...')` so CLI exits 2; malformed JSON, shallow array-root rejection, valid reports, stdin loading and compare exit codes stay unchanged.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v451/hidden/test_t1.py` (base 6 failed/4 passed; fixed 10 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates38` / `brave-orbit-45` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 130.1 s; model calls 3, edit steps 2, errors
  `["ValueError: empty region block", "ValueError: empty region block"]`,
  diff_lines 0.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/self_code_diff.py`
  (`except (OSError, ValueError, RecursionError)` wrapping as
  `ValueError(f"could not read {path}: {exc}")`); hidden tests placed in new
  separate file `tests/test_self_code_diff_load_deep_json_recursion.py`.
- Targeted tests: self_code_diff pattern group (3 existing + 10 hidden)
  **194 passed**.
- Real-issue tally after v451: **204/426**.

Artifacts: `data/cava_selfmaint_v451/results/`; session summary `tmp/unattended_v448_451.json` (2/4 PASS, wall 536.2 s, stopped_reason `completed`).
