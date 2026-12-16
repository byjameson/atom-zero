# RESULT: Cava Agent self-maintenance gate v109 - 1/1

Status 2026-12-16: **v109 PASSED 1/1** in the VPS-relayed bounded unattended
session (v108-v110; `threshold 0`, `max-failures 2`).

- Base commit: `f3715f29`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector:
  `src/atomzero/morphology.py:strip_query_stopwords:find:word.lower() not in TURKISH_STOPWORDS`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v109/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 86.3 s, gate 92.5 s; model calls 2 (plan + edit), edit steps
  1, errors none, `diff_lines: 11`.
- Model fix: `strip_query_stopwords` filters with
  `turkish_lower(word) not in TURKISH_STOPWORDS` while returning the original
  tokens, so uppercase Turkish stopwords (`ICIN`, `GIBI`, `DEGIL`, `COK`,
  `ONCE`, `SEY`, `VE`) are dropped like their lowercase forms. All hidden
  tests passed on the first edit.
- Decision: record **1/1 PASS**; task consumed.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/morphology.py` and regression test
  `test_morphology_strip_query_stopwords_folds_turkish_case` added to
  `tests/test_real_issue_regressions.py` (Turkish strings written as ASCII
  escapes); targeted tests 132 passed.
- Real-issue tally after v109: **58/87** (v108 57/86, v109 1/1).

Artifacts: `data/cava_selfmaint_v109/results/`.
