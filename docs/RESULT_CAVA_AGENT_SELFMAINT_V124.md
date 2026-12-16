# RESULT: Cava Agent self-maintenance gate v124 - 0/1

Status 2026-12-16: v124 failed **0/1** in the VPS-relayed bounded unattended
session (v123-v125; `threshold 0`, `max-failures 2`). Model failure; task
consumed, not reusable. No capability claim follows.

- Base commit: `151d3c33`; `gate_loop --validate` reported `verdict: ok`
  before the run (base_passed false, reference_passed true).
- Selector:
  `src/atomzero/instruction_verifier.py:_arithmetic:find:r"\b(\d+)\s+trays?\s+hold\s+(\d+)\s+parts?\b",`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v124/hidden/test_t1.py` (5 tests: comma form, no-count
  form, existing frames, cue/style checks).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 296.0 s, gate 300.0 s; model calls 1 recorded plus two
  failed requests, edit steps 2, `diff_lines: 0`.
- Trace: baseline `3 failed, 2 passed` with
  `IndexError: no such group` at
  `first, second = int(match.group(1)), int(match.group(2))` for the
  single-group `parts? each` frame. The plan correctly asked for a
  two-group tray frame. Both the edit and the single repair attempt ended
  with `RuntimeError: model request failed: timed out` (120 s each), so no
  block was applied and the hidden tests stayed failed.
- Failure mode: model-endpoint timeout, not a rejected edit. This is the
  first timeout-family failure in the v120-v125 window; the empty-fence
  family is absent here.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/instruction_verifier.py` (replace the single-group bare
  `parts each` frame with a two-group
  `trays?,? (with|and|holding)? <m> parts each` frame, which also removes
  the IndexError) and regression test
  `test_instruction_verifier_trays_comma_parts_each_multiplies` added to
  `tests/test_real_issue_regressions.py`. Not a gate pass.
- Real-issue tally after v124: **66/102** (v123 66/101, v124 0/1).

Artifacts: `data/cava_selfmaint_v124/results/`.
