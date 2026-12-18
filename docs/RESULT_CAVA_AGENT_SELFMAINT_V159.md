# RESULT: Cava Agent self-maintenance gate v159 - 1/1

Status 2026-12-18: v159 passed **1/1** in the bounded unattended session on a
Colab T4 endpoint relayed through the VPS. The real fix passed. No capability
claim follows.

- Base commit: `12cd8092`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector:
  `src/atomzero/plan_audit.py:load_session_plan_runs:find:return [dict(run) for run in runs[-limit:] if isinstance(run, dict)]`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v159/hidden/test_t1.py` (2 tests: the limit counts
  valid runs, valid runs are still limited).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over the VPS relay,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 101.6 s; model calls 3, edit steps 1, `diff_lines: 13`.
- Trace: baseline `1 failed, 1 passed`. The edit filters before slicing
  (`[dict(run) for run in runs if isinstance(run, dict)][-limit:]`), and the
  hidden suite reported `2 passed`. One repair request was rejected with
  `ValueError: edit produced no change` after the edit had already passed.
- Decision: record **1/1**.
- Product fix: the reference fix is applied to
  `src/atomzero/plan_audit.py` with a regression test in
  `tests/test_plan_audit.py`.
- Real-issue tally after v159: **81/137** (v158 80/136, v159 1/1).

Artifacts: `data/cava_selfmaint_v159/results/`.
