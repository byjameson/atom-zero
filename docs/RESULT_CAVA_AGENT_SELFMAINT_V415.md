# RESULT: Cava Agent self-maintenance gate v415 - 1/1 PASS

Status 2026-12-23: v415 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The model extended the control-character check in `_text` to reject DEL (0x7f); hidden tests passed.

- Base commit: `a97832b9` (package commit `da780f29`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/tool_planner.py:_text:lines:43:43`.
  Contract: DEL (0x7f) in any text argument or planner request must raise `ToolPlanError('... contains control characters')`; existing C0 rejection, allowed tab/newline, ordinary Unicode and valid plans stay unchanged.
- Hidden tests: 12 collected tests in `data/cava_selfmaint_v415/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates29` / `noble-orbit-0f` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 89.3 s; wall 123.6 s; model calls 4, edit steps 1, errors `[]`, diff_lines 14.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/tool_planner.py` (`_text` rejects `ord(ch) == 127` in addition to C0 controls); hidden tests placed in
  new separate file `tests/test_tool_planner_text_del_control_char.py`.
- Targeted tests: `tests/test_tool_planner*.py`, `test_plan_audit.py` **89 passed** (existing + 12 hidden).
- Real-issue tally after v415: **190/393**.

Artifacts: `data/cava_selfmaint_v415/results/`; session summary `tmp/unattended_v412_415.json` (stopped_reason `completed`, wall 489.5 s).
