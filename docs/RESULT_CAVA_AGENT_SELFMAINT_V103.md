# RESULT: Cava Agent self-maintenance gate v103 - 1/1

Status 2026-12-16: **v103 PASSED 1/1** in the VPS-relayed bounded unattended
session (v102-v104; `threshold 0`, `max-failures 2`).

- Base commit: `c34aac90`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector:
  `src/atomzero/verifier_pipeline.py:verify_prompt:find:if chosen < 3`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v103/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 79.5 s, gate 85.3 s; model calls 2 (plan + edit), edit steps
  1, errors none, `diff_lines: 14`.
- Model fix: the source-label block uses
  `if chosen < len(flat) and candidates[chosen] == flat[chosen]:` so sampled
  candidates keep their adapter label instead of falling through to
  `"repair"`. All hidden tests passed on the first edit.
- Decision: record **1/1 PASS**; task consumed.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/verifier_pipeline.py` and regression test
  `test_verifier_pipeline_sampled_candidate_keeps_source_label` added to
  `tests/test_real_issue_regressions.py`; targeted tests 198 passed.
- Real-issue tally after v103: **54/81** (v102 53/80, v103 1/1).

Artifacts: `data/cava_selfmaint_v103/results/`.
