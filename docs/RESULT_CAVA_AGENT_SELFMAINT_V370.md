# RESULT: Cava Agent self-maintenance gate v370 - 1/1 PASS

Status 2026-12-23: v370 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The first edit handled non-finite persisted task values and all 14 hidden tests passed. The reference fix is applied to the product; no capability claim follows.

- Base commit: `dde03c39` (package commit `0cf8d7dd`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/tool_planner.py:execute_plan:lines:294:303`. Contract: `tool_planner_execute_plan_infinite_task_values_overflow`.
- Hidden tests: 14 collected tests in `data/cava_selfmaint_v370/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates18` / `calm-hawk-f6` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 58.6 s; wall 91.6 s; model calls 2,
  edit steps 1, errors `[]`.
- Trace: baseline 9 failed / 5 passed; first edit (diff_lines 20) added OverflowError to both persisted task conversion except tuples and passed 14/14 in one round.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/tool_planner.py`; hidden tests placed in
  NEW separate file `tests/test_tool_planner_execute_plan_infinite_task_values_overflow.py`.
- Targeted tests: `tests/test_tool_planner*.py` **60 passed** (existing + 14 hidden).
- Real-issue tally after v370: **172/348**.

Artifacts: `data/cava_selfmaint_v370/results/`.
