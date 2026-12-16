# RESULT: Cava Agent self-maintenance gate v104 - 0/1

Status 2026-12-16: v104 failed **0/1** in the VPS-relayed bounded unattended
session (v102-v104; `threshold 0`, `max-failures 2`). Model failure; task
consumed, not reusable. No capability claim follows.

- Base commit: `c34aac90`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector:
  `src/atomzero/skills.py:execute_chain:find:if index and carry_context and not uses_previous:`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v104/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 191.6 s, gate 197.7 s; model calls 3 (plan + edit + repair),
  edit steps 2, errors both times
  `ValueError: collateral change: preserved region token missing: uses_previous`,
  `diff_lines: 0`.
- Failure mode: both the first edit and the repair removed the
  `uses_previous` name from the replacement region, failing the preserve rule
  before any change was applied. The hidden tests stayed failed.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/skills.py` (query `{previous}` replacement runs whenever
  `index and carry_context`, labelled previous output only when
  `uses_previous` is false and no placeholder) with regression test
  `test_skills_chain_previous_placeholder_with_previous_prompt` in
  `tests/test_real_issue_regressions.py`. Not a gate pass.
- Session outcome: v102 0/1, v103 1/1, v104 0/1; pass_rate 0.3333, wall
  573.9 s, `stopped_reason: completed`; cleanup exit 0.
- Real-issue tally after v104: **54/82** (v102 0/1 -> 53/80, v103 1/1 -> 54/81,
  v104 0/1 -> 54/82).

Artifacts: `data/cava_selfmaint_v104/results/`.
