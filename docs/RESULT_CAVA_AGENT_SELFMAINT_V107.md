# RESULT: Cava Agent self-maintenance gate v107 - 0/1

Status 2026-12-16: v107 failed **0/1** in the VPS-relayed bounded unattended
session (v105-v107; `threshold 0`, `max-failures 2`). Model failure; task
consumed, not reusable. No capability claim follows.

- Base commit: `148bfb8c`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector:
  `src/atomzero/instruction_check.py:check_reply:find:if kind == "json_keys":`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v107/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 279.1 s, gate 284.7 s; model calls 3 (plan + edit + repair),
  edit steps 2, errors both times `ValueError: empty region block`,
  `diff_lines: 0`.
- Failure mode: the first output and the repair were long runs of empty fenced
  blocks instead of statements (the repair also contained prompt fragments), so
  region extraction produced an empty block and nothing was applied. The hidden
  tests stayed failed.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/instruction_check.py` (scan every `{` with
  `json.JSONDecoder().raw_decode`, accept the first object with all keys, keep
  `missing=` / `no_json` / `bad_json` notes) and regression test
  `test_instruction_check_scans_json_objects` added to
  `tests/test_real_issue_regressions.py`. Not a gate pass.
- Session outcome: v105 1/1, v106 1/1, v107 0/1; pass_rate 0.6667, wall
  540.1 s, `stopped_reason: completed`; cleanup exit 0.
- Real-issue tally after v107: **56/85** (v105 1/1 -> 55/83, v106 1/1 -> 56/84,
  v107 0/1 -> 56/85).

Artifacts: `data/cava_selfmaint_v107/results/`.
