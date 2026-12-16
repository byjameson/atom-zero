# RESULT: Cava Agent self-maintenance gate v112 - 1/1

Status 2026-12-16: **v112 PASSED 1/1** in the VPS-relayed bounded unattended
session (v111-v113; `threshold 0`, `max-failures 2`).

- Base commit: `70c145fc`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector:
  `src/atomzero/relations.py:extract_relations:find:limit = max(1, min(int(limit), 500))`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v112/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 88.3 s, gate 94.2 s; model calls 2 (plan + edit), edit steps
  1, errors none, `diff_lines: 13`.
- Model fix: `extract_relations` clamps `limit` with
  `max(1, min(int(limit), 5000))`, so `relation_path(..., limit=5000)` reaches
  edges sorted after the first 500; default limit, invalid fallback, filters
  and provenance fields unchanged. All hidden tests passed on the first edit.
- Decision: record **1/1 PASS**; task consumed.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/relations.py` and regression test
  `test_relations_extract_relations_limit_allows_5000` added to
  `tests/test_real_issue_regressions.py`; targeted tests 116 passed.
- Real-issue tally after v112: **59/90** (v111 58/89, v112 1/1).

Artifacts: `data/cava_selfmaint_v112/results/`.
