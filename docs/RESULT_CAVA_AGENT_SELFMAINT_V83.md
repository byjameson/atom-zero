# RESULT: Cava Agent self-maintenance gate v83 - 0/1

Status 2026-12-16: v83 failed **0/1** in the VPS-relayed bounded unattended
session (v83-v86; `threshold 0`, `max-failures 2`). Model failure; task
consumed, not reusable. No capability claim follows.

- Base commit: `56c448d0`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector: `src/atomzero/aisc_spec.py:_default_generated_on:find:return
  date.fromisoformat(candidate).isoformat()`.
- Hidden test: human-authored from the timestamp audit/prepared candidate.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK` (server `MAX_NEW_TOKENS=512`, 3072 prompt-token cap, generation
  lock).
- Wall time: task 167.7 s, gate 173.1 s; model calls 3 (plan + edit + repair),
  edit steps 2, errors `["ValueError: edit produced no change"]`, `diff_lines:
  19`.
- Failure mode: first edit replaced the selector return with `try: dt =
  datetime.fromisoformat(candidate) ... except (ValueError, TypeError): return
  values["calibration_date"]`, but (1) `datetime` was not imported in the
  rewritten block (module only imported `date`), raising
  `NameError: name 'datetime' is not defined` so both hidden tests failed, and
  (2) the preceding line still truncated `candidate =
  created.strip()[:10]`, discarding offsets, fractional seconds and trailing
  `Z`/`z`. The repair returned the identical block; apply_edit detected no
  change (`ValueError: edit produced no change`). No improved block was
  applied.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/aisc_spec.py` (`_default_generated_on` imports `datetime`,
  normalizes full stripped `created` with trailing `Z`/`z` to `+00:00`, parses
  as ISO datetime, converts aware values with `astimezone()`, keeps date-only
  strings and falls back to `calibration_date` for invalid/missing input) with
  regression test
  `test_aisc_default_generated_on_converts_aware_created_to_local_date` in
  `tests/test_real_issue_regressions.py`. Not a gate pass.
- Session outcome: v84 1/1 PASS, v85 1/1 PASS, v86 1/1 PASS; pass_rate 0.75,
  wall 396.5 s, `stopped_reason: completed`; cleanup exit 0.
- Real-issue tally after v86: **42/64** (v83 0/1 -> 39/61, v84 1/1 -> 40/62,
  v85 1/1 -> 41/63, v86 1/1 -> 42/64).

Artifacts: `data/cava_selfmaint_v83/results/`.
