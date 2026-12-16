# RESULT: Cava Agent self-maintenance gate v114 - 1/1

Status 2026-12-16: **v114 PASSED 1/1** in the VPS-relayed bounded unattended
session (v114-v116; `threshold 0`, `max-failures 2`).

- Base commit: `9677b500`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector:
  `src/atomzero/consensus.py:cluster_claims:find:if score >= min_overlap and score > best and _compatible(`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v114/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 82.0 s, gate 88.6 s; model calls 2 (plan + edit), edit steps
  1, errors none, `diff_lines: 14`.
- Model fix: the membership test uses
  `all(_compatible(row["text"], claim["text"]) for claim in cluster["claims"])`
  so a claim joins only when compatible with every claim in the cluster;
  conflicting 8-hour and 10-hour claims no longer share a cluster. All hidden
  tests passed on the first edit.
- Decision: record **1/1 PASS**; task consumed.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/consensus.py` and regression test
  `test_consensus_cluster_claims_checks_all_numbers` added to
  `tests/test_real_issue_regressions.py`; targeted tests 150 passed.
- Real-issue tally after v114: **60/92** (v113 59/91, v114 1/1).

Artifacts: `data/cava_selfmaint_v114/results/`.
