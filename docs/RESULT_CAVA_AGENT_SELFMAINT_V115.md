# RESULT: Cava Agent self-maintenance gate v115 - 0/1

Status 2026-12-16: v115 failed **0/1** in the VPS-relayed bounded unattended
session (v114-v116; `threshold 0`, `max-failures 2`). Model failure; task
consumed, not reusable. No capability claim follows.

- Base commit: `9677b500`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector:
  `src/atomzero/evaluation.py:verify_archive:find:forbidden = sorted(set(entry) & FORBIDDEN_ARCHIVE_KEYS)`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v115/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 158.3 s, gate 164.7 s; model calls 3 (plan + edit + repair),
  edit steps 2, errors both times
  `ValueError: region block must contain statements, not a full function/class`,
  `diff_lines: 0`.
- Failure mode: the model tried to define a nested helper function
  (`def collect_forbidden_keys(...)`) inside the selected assignment region;
  the strict region parser rejects function definitions, and the repair
  repeated the same shape, so nothing was applied and the hidden tests stayed
  failed.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/evaluation.py` (recursive key/path collection over nested
  mappings and lists into the existing sorted `forbidden` list) and regression
  test `test_evaluation_verify_archive_rejects_nested_forbidden_keys` added to
  `tests/test_real_issue_regressions.py`. Not a gate pass.
- Real-issue tally after v115: **60/93** (v114 60/92, v115 0/1).

Artifacts: `data/cava_selfmaint_v115/results/`.
