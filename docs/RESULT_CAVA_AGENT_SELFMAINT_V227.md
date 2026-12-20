# RESULT: Cava Agent self-maintenance gate v227 - 0/1

Status 2026-12-21: v227 failed **0/1** in the bounded unattended session on
the live fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel.
For the `--replace-region ...:lines:272:284` selector the model emitted 1,200
characters of repeated fenced python openers with no replacement statements;
both the first edit and the repair round raised `ValueError: empty region
block`, hidden stayed at baseline 4 passed / 3 failed (`diff_lines: 0`). The
real reference fix is applied to the product. No capability claim follows.

- Base commit: `485a3c98` (package commit `2c76d1f2`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 3 failed / 4 passed,
  reference hidden 7 passed, selector resolved `(272, 284)` 13 lines, targeted
  `tests/test_tool_planner.py` 24 passed before hidden append).
- Selector: `--replace-region
  src/atomzero/tool_planner.py:execute_plan:lines:272:284` (results init,
  evidence preflight, and loop header). Contract: `execute_plan` must reject
  up front (error, `results: []`, no task changes) when a `task_complete`
  target is neither already present nor allocated by an earlier `task_add` in
  the same plan, while preserving valid add-then-complete plans, existing-task
  completion, missing-task errors, evidence preflight, and
  confirmation-required behavior.
- Hidden tests: 7 collected tests in
  `data/cava_selfmaint_v227/hidden/test_t1.py` (add-then-missing-complete
  leaves no task; two-adds-then-missing-complete leaves no tasks; existing
  tasks preserved on rejection; controls for add-then-valid-complete,
  completing existing task, missing complete alone error without mutation,
  evidence preflight and confirmation-required unchanged).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://tomorrow-tribes-rocket-boom.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (endpoint already warm).
- Wall time: task 342.1 s; model calls 3, edit steps 2, `diff_lines: 0`;
  errors `["ValueError: empty region block", "ValueError: empty region
  block"]`.
- Trace: baseline `4 passed, 3 failed`; plan; first model raw 1,200 chars of
  repeated fenced python openers; edit raised `empty region block`; repair
  raw identical fence noise; repair raised `empty region block`; final hidden
  `4 passed, 3 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (compute known task IDs, simulate
  `task_add` allocations via `next_task`, and return error with
  `results: []` up front when a `task_complete` target is unknown) is applied
  to `src/atomzero/tool_planner.py`; the 7 hidden tests are appended to
  `tests/test_tool_planner.py` (**31 passed**).
- Real-issue tally after v227: **105/205** (v226 105/204, v227 0/1).

Artifacts: `data/cava_selfmaint_v227/results/`.
