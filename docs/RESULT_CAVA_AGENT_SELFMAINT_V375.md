# RESULT: Cava Agent self-maintenance gate v375 - 1/1 FAIL

Status 2026-12-23: v375 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The first edit reduced hidden failures to 1 failed / 11 passed, and the repair was rejected as unparseable; final 1 failed / 11 passed. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `bf076d37` (package commit `c94c1b5a`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/experts.py:_json_safe:lines:45:46`. Contract: `experts_json_safe_huge_int_serialization`.
- Hidden tests: 12 collected tests in `data/cava_selfmaint_v375/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates19` / `zesty-eagle-2a` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 88.3 s; wall 117.8 s; model calls 3,
  edit steps 2, errors `['ValueError: region block does not parse: unterminated string literal (detected at line 19) (<unknown>, line 19)']`.
- Trace: baseline 8 failed / 4 passed; first edit (diff_lines 19) improved hidden tests to 1 failed / 11 passed; repair edit was rejected with `ValueError: region block does not parse`; final 1 failed / 11 passed.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/experts.py`; hidden tests placed in
  NEW separate file `tests/test_experts_json_safe_huge_int_serialization.py`.
- Targeted tests: `tests/test_experts*.py` **40 passed** (existing + 12 hidden).
- Real-issue tally after v375: **175/353**.

Artifacts: `data/cava_selfmaint_v375/results/`.
