# RESULT: Cava Agent self-maintenance gate v116 - 1/1

Status 2026-12-16: **v116 PASSED 1/1** in the VPS-relayed bounded unattended
session (v114-v116; `threshold 0`, `max-failures 2`).

- Base commit: `9677b500`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector:
  `src/atomzero/skill_tools.py:date_offset:find:result = base + timedelta(days=days + 7 * weeks)`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v116/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 96.0 s, gate 101.8 s; model calls 2 (plan + edit), edit steps
  1, errors none, `diff_lines: 13`.
- Model fix: the day delta is clamped with
  `max(-100000, min(100000, days + 7 * weeks))` before `timedelta` is
  constructed, so huge positive or negative offsets land outside the supported
  date span and raise `SkillToolError("date out of range")` instead of
  `OverflowError`; valid in-range offsets are unchanged. All hidden tests
  passed on the first edit.
- Decision: record **1/1 PASS**; task consumed.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/skill_tools.py` and regression test
  `test_skill_tools_date_offset_huge_offsets` added to
  `tests/test_real_issue_regressions.py`; targeted tests 150 passed.
- Real-issue tally after v116: **61/94** (v115 60/93, v116 1/1).

Artifacts: `data/cava_selfmaint_v116/results/`.
