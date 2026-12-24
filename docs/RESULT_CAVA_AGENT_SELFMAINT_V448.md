# RESULT: Cava Agent self-maintenance gate v448 - 0/1 FAIL

Status 2026-12-24: v448 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates38`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). Both edit attempts were rejected with `ValueError: empty region block` (the model produced no usable region body), so no diff was produced (`diff_lines 0`) and the hidden tests were never reached. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `72466c59` (package commit `2d8e0197`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/instruction_repair.py:_json_repairs:lines:246:255`.
  Contract: deep JSON candidates must be skipped without `RecursionError` or partial/inner repairs and must not stop later answers; shallow fenced/nested extraction, case-insensitive keys, dedup, invalid JSON/missing keys and empty keys stay unchanged.
- Hidden tests: 12 collected tests in `data/cava_selfmaint_v448/hidden/test_t1.py` (base 7 failed/5 passed; fixed 12 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates38` / `brave-orbit-45` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 147.9 s; model calls 3, edit steps 2, errors
  `["ValueError: empty region block", "ValueError: empty region block"]`,
  diff_lines 0.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/instruction_repair.py`
  (move dict/key/encode checks inside the try; catch `RecursionError` with
  `break` per answer, keep `ValueError`/`TypeError` continue); hidden tests
  placed in new separate file
  `tests/test_instruction_repair_json_repairs_deep_json_recursion.py`.
- Targeted tests: instruction_repair pattern group (5 existing + 12 hidden)
  **226 passed**.
- Real-issue tally after v448: **202/423**.

Artifacts: `data/cava_selfmaint_v448/results/`; session summary `tmp/unattended_v448_451.json` (2/4 PASS, wall 536.2 s, stopped_reason `completed`).
