# RESULT: Cava Agent self-maintenance gate v438 - 0/1 FAIL

Status 2026-12-24: v438 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates35`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model's edit added a non-string type check but raised a different message (`gate.method must be a string`) for `None`/bool and did not match the frozen contract's existing `ValueError('gate.method is required')` message, so hidden control tests failed; the repair attempt was rejected with `ValueError: edit produced no change`. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `5850a22d` (package commit `94fca59b`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/improvement.py:_gate_fields:lines:815:817`.
  Contract: `_gate_fields()` must require `method` to be a non-empty string after stripping (raise `ValueError('gate.method is required')` for non-strings/missing/blank) and strip/truncate to 80 chars; valid gate recording and existing gate count/approval validations stay unchanged.
- Hidden tests: 13 collected tests in `data/cava_selfmaint_v438/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates35` / `zesty-eagle-70` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 79.1 s; model calls 3, edit steps 2, errors `["ValueError: edit produced no change"]`, diff_lines 19.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/improvement.py`
  (strict string method check raising `ValueError("gate.method is required")`, then strip/truncate 80); hidden tests placed in
  new separate file `tests/test_improvement_gate_fields_method_type_validation.py`.
- Targeted tests: improvement/real-issue pattern group (5 files including 13 hidden) **308 passed**.
- Real-issue tally after v438: **196/414**.

Artifacts: `data/cava_selfmaint_v438/results/`; session summary `tmp/unattended_v436_439.json`.
