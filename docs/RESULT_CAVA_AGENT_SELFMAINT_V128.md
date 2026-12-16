# RESULT: Cava Agent self-maintenance gate v128 - 0/1

Status 2026-12-16: v128 failed **0/1** when it was relaunched alone after the
v126-v128 session stopped at `max-failures`. Model failure; task consumed, not
reusable. No capability claim follows.

- Base commit: `c679b63d`; `gate_loop --validate` reported `verdict: ok`
  before the run (base_passed false, reference_passed true).
- Selector:
  `src/atomzero/verifier_pipeline.py:verify_prompt:find:candidates[chosen] == flat[chosen]`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v128/hidden/test_t1.py` (2 tests: adapter attribution
  after repair de-duplicates, genuine repair label).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 116.0 s, gate 122.0 s; model calls 3, edit steps 2,
  `diff_lines: 13`.
- Trace: baseline `1 failed, 1 passed` (`assert 'repair' == 'hard'`). The edit
  dropped the value comparison and kept only `if chosen < len(flat):`, so the
  de-duplicated case still reports the wrong adapter (`format`) and the genuine
  repair case is also mislabelled `format`; both hidden tests failed. The
  repair was rejected with `ValueError: edit produced no change`.
- Failure mode: index-based attribution is still used after de-duplication
  shifts the indices.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: the reference fix (attribute a candidate by its
  value's first original position, keep `repair` for real repairs) was applied
  to `src/atomzero/verifier_pipeline.py`, and regression test
  `test_verifier_pipeline_source_survives_repair_dedupe` was added to
  `tests/test_real_issue_regressions.py`.
- Real-issue tally after v128: **66/106** (v127 66/105, v128 0/1).

Artifacts: `data/cava_selfmaint_v128/results/`.
