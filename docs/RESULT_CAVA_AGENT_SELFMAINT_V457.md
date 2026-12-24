# RESULT: Cava Agent self-maintenance gate v457 - 0/1 FAIL

Status 2026-12-24: v457 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates40`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). Both edit attempts were rejected with `ValueError: empty region block` (the model produced no usable region body), so no diff was produced (`diff_lines 0`) and the hidden tests were never reached. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `7d5147e4` (package commit `74441fd3`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/experts.py:LocalRegistry.list:lines:187:195`.
  Contract: deep manifest JSON must become a malformed-manifest row without aborting other rows; valid manifests, malformed/non-object JSON, invalid UTF-8, path fields and directory-order behavior stay unchanged.
- Hidden tests: 9 collected tests in `data/cava_selfmaint_v457/hidden/test_t1.py` (base 4 failed/5 passed; fixed 9 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates40` / `swift-orbit-7a` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 120.4 s; model calls 3, edit steps 2, errors
  `["ValueError: empty region block", "ValueError: empty region block"]`,
  diff_lines 0.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/experts.py`
  (`RecursionError` added to the malformed-manifest except tuple); hidden
  tests placed in new separate file
  `tests/test_experts_list_deep_json_manifest_recursion.py`.
- Targeted tests: experts pattern group (4 existing + 9 hidden)
  **62 passed**.
- Real-issue tally after v457: **207/432**.

Artifacts: `data/cava_selfmaint_v457/results/`; session summary `tmp/unattended_v456_459.json` (3/4 PASS, wall 452.4 s, stopped_reason `completed`).
