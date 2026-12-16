# RESULT: Cava Agent self-maintenance gate v94 - 1/1

Status 2026-12-16: **v94 PASSED 1/1** in the VPS-relayed bounded unattended
session (v93-v95; `threshold 0`, `max-failures 2`).

- Base commit: `5d7deb0b`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector: `src/atomzero/recall_router.py:_facts:find:facts["city"] = _clean(match.group(1))`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v94/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 63.2 s, gate 69.0 s; model calls 2 (plan + edit), edit steps
  1, errors none, `diff_lines: 3`.
- Model fix: `_facts` trims the greedy city capture at the sentence boundary:
  `facts["city"] = _clean(match.group(1).split('.')[0].strip())`. Both hidden
  tests passed on the first edit.
- Decision: record **1/1 PASS**; task consumed.
- Human-reviewed product fix: reference fix (`re.split(r"\.\s+", ...)`) applied
  to `src/atomzero/recall_router.py` and regression test
  `test_recall_city_capture_stops_at_sentence_boundary` added to
  `tests/test_real_issue_regressions.py`; targeted tests 144 passed.
- Real-issue tally after v94: **48/72** (v93 0/1 -> 47/71, v94 1/1 -> 48/72).

Artifacts: `data/cava_selfmaint_v94/results/`.
