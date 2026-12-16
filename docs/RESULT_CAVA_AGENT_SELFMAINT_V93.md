# RESULT: Cava Agent self-maintenance gate v93 - 0/1

Status 2026-12-16: v93 failed **0/1** in the VPS-relayed bounded unattended
session (v93-v95; `threshold 0`, `max-failures 2`). Model failure; task
consumed, not reusable. No capability claim follows.

- Base commit: `5d7deb0b`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector: `src/atomzero/copy_tool.py:_bracket_blocks:find:while index < length:`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v93/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 150.2 s, gate 155.6 s; model calls 3 (plan + edit + repair),
  edit steps 2, error `ValueError: edit produced no change` on the repair.
- Failure mode: the first edit changed the outer scan condition to
  `if text[index] != "[" or quote is not None:` without initializing `quote`
  before the loop, raising `UnboundLocalError` for every bracket input
  (3 hidden tests failed after apply). The repair returned the identical block, so
  the region editor rejected it as no change and the test stayed 3 failed.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/copy_tool.py` (outer scan tracks quote state and ignores `[`
  inside quoted text outside bracket blocks) with regression test
  `test_copy_tool_bracket_blocks_ignore_quoted_brackets` in
  `tests/test_real_issue_regressions.py`. Not a gate pass.
- Session outcome: v93 0/1, v94 1/1, v95 1/1; pass_rate 0.6667, wall 397.2 s,
  `stopped_reason: completed`; cleanup exit 0.
- Real-issue tally after v95: **49/73** (v93 0/1 -> 47/71, v94 1/1 -> 48/72,
  v95 1/1 -> 49/73).

Artifacts: `data/cava_selfmaint_v93/results/`.
