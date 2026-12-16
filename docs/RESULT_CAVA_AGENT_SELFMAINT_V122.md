# RESULT: Cava Agent self-maintenance gate v122 - 0/1

Status 2026-12-16: v122 failed **0/1** in the VPS-relayed bounded unattended
session (v120-v122; `threshold 0`, `max-failures 2`). Model failure; task
consumed, not reusable. No capability claim follows.

- Base commit: `3253d5b8`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector:
  `src/atomzero/briefing.py:delete_task_tag:find:for task in tasks:`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v122/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 289.1 s, gate 295.4 s; model calls 3 (plan + edit + repair),
  edit steps 2; both edits rejected with `ValueError: empty region block`,
  `diff_lines: 0`.
- Failure mode: the model produced an empty region block for the selected
  mutation loop on both the edit and the repair attempt, so no change was
  applied and the hidden tests stayed failed. This repeats the empty-fence
  failure family seen in v102, v107 and v110.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/briefing.py` (two-phase collect-then-apply loop so a failed
  delete raises before mutating tasks) and regression test
  `test_briefing_delete_task_tag_failure_is_atomic` added to
  `tests/test_real_issue_regressions.py`. Not a gate pass.
- Real-issue tally after v122: **65/100** (v121 65/99, v122 0/1).

Artifacts: `data/cava_selfmaint_v122/results/`.
