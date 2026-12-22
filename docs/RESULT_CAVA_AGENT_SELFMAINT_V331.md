# RESULT: Cava Agent self-maintenance gate v331 - 0/1 FAIL

Status 2026-12-22: v331 **failed 0/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The model edit improved most hidden
tests (14 passed / 1 failed) but repair produced no change; gate failed. The
real reference fix is applied to the product. No capability claim follows.

- Base commit: `8aec2d5c` (package commit `50150dfa`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 7 failed, 8 passed;
  reference hidden 15 passed).
- Selector: `--replace-region src/atomzero/tool_planner.py:_extract_json:lines:145:159`.
  Contract: task `tool_planner_extract_json_nested_plan_bypass`.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v331/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates8` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 81.2 s; wall 99.4 s; model calls 4, edit steps 2,
  `diff_lines: 26`, errors `['ValueError: edit produced no change']`.
- Trace: model edit reached 14 passed / 1 failed (baseline 8 passed / 7
  failed); repair produced no change.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/tool_planner.py`; hidden
  tests placed in NEW separate file
  `tests/test_tool_planner_extract_json_nested_plan_bypass.py`.
- Targeted tests: `tests/test_tool_planner.py tests/test_plan_audit.py
  tests/test_tool_planner_extract_json_nested_plan_bypass.py` **63 passed** (48
  prior + 15 hidden).
- Real-issue tally after v331: **152/309** (v330 152/308, v331 0/1 fail).

Artifacts: `data/cava_selfmaint_v331/results/`.
