# RESULT: Cava Agent self-maintenance gate v125 - 0/1

Status 2026-12-16: v125 failed **0/1** in the VPS-relayed bounded unattended
session (v123-v125; `threshold 0`, `max-failures 2`). Model failure with a
self-inflicted `NameError`; task consumed, not reusable. No capability claim
follows.

- Base commit: `151d3c33`; `gate_loop --validate` reported `verdict: ok`
  before the run (base_passed false, reference_passed true).
- Selector:
  `src/atomzero/version_diff.py:audit_document_diff:find:"changed": len(diff["changed"]),`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v125/hidden/test_t1.py` (5 tests: boolean plus count,
  identical documents, pure addition, one changed block, key preservation).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Run note: the first attempt on this gate was killed by the local harness
  timeout at the 600 s session cap while the model was still generating; it
  produced no verdict. The loop was relaunched for v125 alone and this
  document reports that complete run. The interrupted attempt is recorded
  here rather than silently discarded.
- Wall time: task 335.3 s, gate 340.2 s, loop 423.0 s; model calls 3,
  edit steps 2, `diff_lines: 17`.
- Trace: baseline `5 failed` with `KeyError: 'changed_blocks'`. The first edit
  was rejected with `ValueError: empty region block`. The repair applied a
  block whose summary used a bare `unchanged` name (the original code reads
  `diff["unchanged"]`), so the suite failed with
  `NameError: name 'unchanged' is not defined` at `version_diff.py:100`.
  The second repair request timed out, leaving the broken block in place.
- Failure mode: empty-first-block followed by an undefined-name regression;
  this is the first v120-v125 case where the harness accepted a block that
  broke the module, because only the targeted hidden tests were re-run.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/version_diff.py` (the block count moves to `changed_blocks`,
  the boolean keeps `changed`), and regression test
  `test_version_diff_summary_reports_changed_blocks_count` added to
  `tests/test_real_issue_regressions.py`. `tests/test_version_diff.py` plus
  the regression file report `132 passed`. Not a gate pass.
- Real-issue tally after v125: **66/103** (v124 66/102, v125 0/1).

Artifacts: `data/cava_selfmaint_v125/results/`.
