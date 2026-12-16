# RESULT: Cava Agent self-maintenance gate v127 - 0/1

Status 2026-12-16: v127 failed **0/1** in the VPS-relayed bounded unattended
session (v126-v128; `threshold 0`, `max-failures 2`). Model failure with a
`TypeError` in the edited branch; task consumed, not reusable. No capability
claim follows.

- Base commit: `c679b63d`; `gate_loop --validate` reported `verdict: ok`
  before the run (base_passed false, reference_passed true).
- Selector:
  `src/atomzero/lora.py:merge_lora:find:if module.base.in_proj_bias is not None:`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v127/hidden/test_t1.py` (2 tests: exact merge with and
  without a base attention bias).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 157.3 s, gate 162.5 s; model calls 3, edit steps 2,
  `diff_lines: 18`.
- Trace: baseline `1 failed, 1 passed`. The edit added an `else` branch that
  calls `delta.squeeze(1)`; `delta` is already one-dimensional, so the hidden
  test fails with `IndexError: Dimension out of range (expected to be in range
  of [-1, 0], but got 1)` at `lora.py:469`. The edit also duplicated the
  adapter zeroing lines. The repair was rejected with
  `ValueError: edit produced no change`.
- Failure mode: squeezing an already 1-D delta, plus a duplicated block.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: the reference fix (create the missing parameter
  from the delta, keep the in-place add for the bias-ful case) was applied to
  `src/atomzero/lora.py`, and regression test
  `test_lora_merge_keeps_bias_adapter_without_base_bias` was added to
  `tests/test_real_issue_regressions.py`.
- Real-issue tally after v127: **66/105** (v126 66/104, v127 0/1).

Artifacts: `data/cava_selfmaint_v127/results/`.
