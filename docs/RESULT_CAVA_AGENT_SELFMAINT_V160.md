# RESULT: Cava Agent self-maintenance gate v160 - 0/1

Status 2026-12-18: v160 failed **0/1** in the bounded unattended session on a
Colab T4 endpoint relayed through the VPS. Model failure with an off-target
edit; the task is consumed. No capability claim follows.

- Base commit: `cf6f1534`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector:
  `src/atomzero/expert_router.py:route_text:find:if code >= 3 and code >= max(doc, math) * 1.5:`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v160/hidden/test_t1.py` (2 tests: an imperative code
  request routes to code, a document question stays document).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over the VPS relay,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 193.7 s; model calls 3, edit steps 2, `diff_lines: 17`.
- Trace: baseline `1 failed, 1 passed`. The edit reordered the math and
  document branches instead of strengthening the code intent, so the hidden
  test still failed; the repair was rejected with
  `ValueError: edit produced no change`.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: the reference fix is applied to
  `src/atomzero/expert_router.py` with a regression test in
  `tests/test_expert_router.py`.
- Real-issue tally after v160: **81/138** (v159 81/137, v160 0/1).

Artifacts: `data/cava_selfmaint_v160/results/`.
