# RESULT: Cava Agent self-maintenance gate v326 - 0/1 FAIL

Status 2026-12-22: v326 **failed 0/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The model emitted a region block
containing a full function (rejected by the shape guard); hidden tests still
failed. The real reference fix is applied to the product. No capability claim
follows.

- Base commit: `cd485e93` (package commit `6b024bb4`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 9 failed, 6 passed;
  reference hidden 15 passed).
- Selector: `--replace-region src/atomzero/copy_router.py:_detect_format:lines:122:130`.
  Contract: task `copy_router_negated_format_phrase`.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v326/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates5` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 76.4 s; wall 107.4 s; model calls 3, edit steps 2,
  `diff_lines: 14`, errors `['ValueError: region block must contain statements,
  not a full function/class']`.
- Trace: model edit diff_lines 14 but final hidden was 8 passed / 7 failed
  (baseline 6 passed / 9 failed); repair rejected by region shape guard.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/copy_router.py`; hidden
  tests placed in NEW separate file `tests/test_copy_router_negated_format_phrase.py`.
- Targeted tests: `tests/test_copy_router.py
  tests/test_copy_router_negated_format_phrase.py` **62 passed** (47 prior + 15
  hidden).
- Real-issue tally after v326: **151/304** (v325 151/303, v326 0/1 fail).

Artifacts: `data/cava_selfmaint_v326/results/`.
