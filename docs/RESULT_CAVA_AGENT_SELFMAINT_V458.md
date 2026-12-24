# RESULT: Cava Agent self-maintenance gate v458 - 1/1 PASS

Status 2026-12-24: v458 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates40`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit wrapped `_extract_json(raw)` in `try/except RecursionError` raising `ToolPlanError("deeply nested JSON text")`, and all 11 hidden tests passed. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `7d5147e4` (package commit `74441fd3`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/tool_planner.py:propose_plan:lines:182:187`.
  Contract: deep provider JSON text (arrays/objects, in prose or steps) must raise ToolPlanError and never RecursionError; valid fenced/prose/direct plans, unknown tools/extra fields, invalid provider inputs and direct nested-object validation stay unchanged.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v458/hidden/test_t1.py` (base 5 failed/6 passed; fixed 11 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates40` / `swift-orbit-7a` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 90.6 s; model calls 2, edit steps 1, errors `[]`,
  diff_lines 16.
- Model diff: `try: value = _extract_json(raw) except RecursionError:
  raise ToolPlanError("deeply nested JSON text")`.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/tool_planner.py`
  (`try: value = _extract_json(raw) except RecursionError as exc: raise
  ToolPlanError("provider returned JSON nested too deeply") from exc`); hidden
  tests placed in new separate file
  `tests/test_tool_planner_propose_plan_deep_provider_json_recursion.py`.
- Targeted tests: tool_planner/plan_audit group (5 existing + 11 hidden)
  **100 passed**.
- Real-issue tally after v458: **208/433**.

Artifacts: `data/cava_selfmaint_v458/results/`; session summary `tmp/unattended_v456_459.json` (3/4 PASS, wall 452.4 s, stopped_reason `completed`).
