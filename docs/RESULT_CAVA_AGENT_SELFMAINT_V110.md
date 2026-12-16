# RESULT: Cava Agent self-maintenance gate v110 - 0/1

Status 2026-12-16: v110 failed **0/1** in the VPS-relayed bounded unattended
session (v108-v110; `threshold 0`, `max-failures 2`). Model failure; task
consumed, not reusable. No capability claim follows.

- Base commit: `f3715f29`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector:
  `src/atomzero/numeric_router.py:route_numeric:find:if _MONEY_ASK_RE.search(last):`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v110/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 294.2 s, gate 300.2 s; model calls 3 (plan + edit + repair),
  edit steps 2, errors both times `ValueError: empty region block`,
  `diff_lines: 0`.
- Failure mode: the first output and the repair were long runs of empty fenced
  blocks instead of statements; region extraction produced an empty block and
  nothing was applied. The hidden tests stayed failed. This repeats the empty
  fence failure mode seen in v102 and v107.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/numeric_router.py` (single-turn branch finds the budget marker
  with `_MONEY_LIMIT_RE`, takes the amount that follows it as the limit, and
  treats the other amount as the spend) and regression test
  `test_numeric_router_budget_amount_order` added to
  `tests/test_real_issue_regressions.py`. Not a gate pass.
- Session outcome: v108 1/1, v109 1/1, v110 0/1; pass_rate 0.6667, wall
  505.3 s, `stopped_reason: completed`; cleanup exit 0.
- Real-issue tally after v110: **58/88** (v108 1/1 -> 57/86, v109 1/1 -> 58/87,
  v110 0/1 -> 58/88).

Artifacts: `data/cava_selfmaint_v110/results/`.
