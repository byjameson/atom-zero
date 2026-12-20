# RESULT: Cava Agent self-maintenance gate v231 - 1/1 passed

Status 2026-12-21: v231 **passed 1/1** in the bounded unattended session on
the live fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel.
On the first edit the model returned replacement statements adding
`limit = max(0, min(int(limit), 20))` and an early `if limit <= 0: return []`
before reading the plan-run store; all hidden tests passed with no repair. The
real reference fix is applied to the product. No capability claim follows from
this single maintenance gate.

- Base commit: `e92354ad` (package commit `338b2c60`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 4 failed / 4 passed,
  reference hidden 8 passed, selector resolved `(227, 232)` 6 lines, targeted
  `tests/test_agent_runtime.py tests/test_plan_audit.py` 65 passed before
  hidden append).
- Selector: `--replace-region
  src/atomzero/agent_runtime.py:AgentSession.plan_runs:lines:227:232` (limit
  clamp, runs lookup, list check, and return filtering). Contract:
  `AgentSession.plan_runs` must return `[]` for `limit <= 0`, while preserving
  positive limits (newest-first, capped at 20), default behavior, non-list
  store handling, dict-only filtering, and deep-copied results.
- Hidden tests: 8 collected tests in
  `data/cava_selfmaint_v231/hidden/test_t1.py` (4 parametrized non-positive
  limits `[0, -1, -5, -25]` return []; controls for positive limits and
  newest-first order/default behavior, cap at 20, non-list store and non-dict
  entries filtering, deep-copied returned rows).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://category-menu-constantly-normal.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (endpoint already warm).
- Wall time: task 95.5 s; model calls 2, edit steps 1, `diff_lines: 15`,
  `errors: []`.
- Trace: baseline `4 passed, 4 failed`; plan; model raw 265 chars added
  `limit = max(0, min(int(limit), 20))` + early `if limit <= 0: return []`;
  edit passed True and hidden tests reported `8 passed in 5.83s`; no repair.
- Decision: record **1/1**; task consumed.
- Product fix: the reference fix (`limit = int(limit); if limit <= 0: return
  []; limit = min(limit, 20)`) is applied to `src/atomzero/agent_runtime.py`;
  the 8 hidden tests are appended to `tests/test_agent_runtime.py`
  (**73 passed** with `tests/test_plan_audit.py`).
- Real-issue tally after v231: **109/209** (v230 108/208, v231 1/1).

Artifacts: `data/cava_selfmaint_v231/results/`.
