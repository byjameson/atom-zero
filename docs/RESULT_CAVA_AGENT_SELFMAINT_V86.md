# RESULT: Cava Agent self-maintenance gate v86 - 1/1

Status 2026-12-16: **v86 PASSED 1/1** in the VPS-relayed bounded unattended
session (v83-v86; `threshold 0`, `max-failures 2`).

- Base commit: `d2cb4c4e`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector: `src/atomzero/tag_classifier.py:TagClassifier.__init__:find:self.examples = examples`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v86/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 58.2 s, gate 63.9 s; model calls 2 (plan + edit), edit steps
  1, errors none, `diff_lines: 15`.
- Model fix: `TagClassifier.__init__` now does `from copy import deepcopy` and
  `self.examples = deepcopy(examples)` so caller mutations of the mapping or
  nested lists do not alter the classifier. Both hidden tests passed on the
  first edit.
- Decision: record **1/1 PASS**; task consumed.
- Human-reviewed product fix: same reference fix applied to
  `src/atomzero/tag_classifier.py` and regression test
  `test_tag_classifier_deep_copies_examples` added to
  `tests/test_real_issue_regressions.py`; targeted tests 157 passed.
- Real-issue tally after v86: **42/64** (v85 1/1 -> 41/63, v86 1/1 -> 42/64).

Artifacts: `data/cava_selfmaint_v86/results/`.
