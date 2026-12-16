# RESULT: Cava Agent self-maintenance gate v106 - 1/1

Status 2026-12-16: **v106 PASSED 1/1** in the VPS-relayed bounded unattended
session (v105-v107; `threshold 0`, `max-failures 2`).

- Base commit: `148bfb8c`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector:
  `src/atomzero/contradictions.py:date_matches:find:1 <= day <= 31`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v106/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 154.0 s, gate 159.7 s; model calls 2 (plan + edit), edit
  steps 1, errors none, `diff_lines: 20`.
- Model fix: `date_matches` keeps month and year bounds, imports
  `date` locally and constructs `date(year, month, day)`, continuing on
  `ValueError`, so impossible dates (`2024-02-31`, `2023-02-29`,
  `February 31, 2024`, `31 April 2024`) are rejected while valid leap days
  and ordinary dates are still reported. All hidden tests passed on the first
  edit.
- Decision: record **1/1 PASS**; task consumed.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/contradictions.py` and regression test
  `test_contradictions_date_matches_rejects_impossible_dates` added to
  `tests/test_real_issue_regressions.py`; targeted tests 150 passed.
- Real-issue tally after v106: **56/84** (v105 55/83, v106 1/1).

Artifacts: `data/cava_selfmaint_v106/results/`.
