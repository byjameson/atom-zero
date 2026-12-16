# RESULT: Cava Agent self-maintenance gate v123 - 1/1

Status 2026-12-16: v123 passed **1/1** in the VPS-relayed bounded unattended
session (v123-v125; `threshold 0`, `max-failures 2`). Task consumed, not
reusable.

- Base commit: `151d3c33`; `gate_loop --validate` reported `verdict: ok`
  before the run (base_passed false, reference_passed true).
- Selector:
  `src/atomzero/answerability.py:AnswerabilityGate.evaluate:find:"applied": self.enabled,`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v123/hidden/test_t1.py` (6 tests: disabled enforce,
  off mode, shadow without profile, enabled below/above threshold, key
  preservation).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 89.5 s, gate 93.8 s; model calls 2 (plan + edit), edit
  steps 1, `diff_lines: 35`.
- Trace: baseline `3 failed, 3 passed` with
  `AssertionError: assert 'below_threshold' == 'no_profile'`. The plan named
  the disabled branch and the reason field. The edit block arrived with
  fenced-code noise (` ``` ```python`), the harness resolved the selected
  statement and applied it (recorded as `lines:380:400`); the hidden suite
  then reported `6 passed`.
- Decision: record **1/1**; do not reuse this task.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/answerability.py` (a disabled gate returns `applied=False`,
  `refused=False` and its own reason instead of `below_threshold`), and
  regression test
  `test_answerability_disabled_enforce_gate_does_not_refuse` added to
  `tests/test_real_issue_regressions.py` (passes).
- Real-issue tally after v123: **66/101** (v122 65/100, v123 1/1).

Artifacts: `data/cava_selfmaint_v123/results/`.
