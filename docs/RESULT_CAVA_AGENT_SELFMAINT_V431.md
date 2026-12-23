# RESULT: Cava Agent self-maintenance gate v431 - 1/1 FAIL

Status 2026-12-24: v431 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 model, SSH port-forwarded). The model added `OverflowError` but also changed clamping semantics to reset any value outside 1..6 to 3 instead of clamping to 1/6, so hidden valid-clamp controls failed (`ValueError: region block does not parse: invalid syntax` was also recorded on an attempt). Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `17635e4a` (package commit `8bd6ebfd`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/briefing.py:plan_goal:lines:1439:1442`.
  Contract: non-finite `max_steps` (±inf) must fall back to 3 like nan/invalid strings; valid/clamped values, goal validation and plan output stay unchanged.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v431/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates33` / `lunar-fox-53` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 101.6 s; wall 130.2 s; model calls 3, edit steps 2, errors `["ValueError: region block does not parse: invalid syntax (<unknown>, line 1)"]`, diff_lines 17.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/briefing.py` (`plan_goal` adds OverflowError to except tuple only); hidden tests placed in
  new separate file `tests/test_briefing_plan_goal_nonfinite_max_steps.py`.
- Targeted tests: `tests/test_briefing*.py`, `test_goal_flow_regression.py` **113 passed** (existing + 10 hidden).
- Real-issue tally after v431: **193/409**.

Artifacts: `data/cava_selfmaint_v431/results/`; session summary `tmp/unattended_v428_431.json` (stopped_reason `too-many-failures`, wall 512.2 s).
