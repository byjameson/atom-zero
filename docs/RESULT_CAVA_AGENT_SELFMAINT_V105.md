# RESULT: Cava Agent self-maintenance gate v105 - 1/1

Status 2026-12-16: **v105 PASSED 1/1** in the VPS-relayed bounded unattended
session (v105-v107; `threshold 0`, `max-failures 2`).

- Base commit: `148bfb8c`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector:
  `src/atomzero/format_router.py:_with_opener:find:if text.lower().startswith(word.lower()):`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v105/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 82.0 s, gate 88.3 s; model calls 2 (plan + edit), edit steps
  1, errors none, `diff_lines: 13`.
- Model fix: `_with_opener` uses
  `re.match(rf"{re.escape(word)}(?![\w'])", text, re.IGNORECASE)` so a longer
  word sharing the opener prefix (`Surely`, `Nobody`) no longer counts as the
  opener, while exact and punctuated openers are still not duplicated. All
  hidden tests passed on the first edit.
- Decision: record **1/1 PASS**; task consumed.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/format_router.py` and regression test
  `test_format_router_opener_requires_word_boundary` added to
  `tests/test_real_issue_regressions.py`; targeted tests 150 passed.
- Real-issue tally after v105: **55/83** (v104 54/82, v105 1/1).

Artifacts: `data/cava_selfmaint_v105/results/`.
