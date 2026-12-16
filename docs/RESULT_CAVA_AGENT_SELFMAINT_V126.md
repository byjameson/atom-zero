# RESULT: Cava Agent self-maintenance gate v126 - 0/1

Status 2026-12-16: v126 failed **0/1** in the VPS-relayed bounded unattended
session (v126-v128; `threshold 0`, `max-failures 2`). Model failure with a
partial fix; task consumed, not reusable. No capability claim follows.

- Base commit: `c679b63d`; `gate_loop --validate` reported `verdict: ok`
  before the run (base_passed false, reference_passed true).
- Selector:
  `src/atomzero/instruction_check.py:check_reply:find:if not any(form in low for form in _word_forms(item))`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v126/hidden/test_t1.py` (4 tests: substring false
  positive, generated stem, plural forms, exact word).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 287.6 s, gate 292.3 s; model calls 3, edit steps 2,
  `diff_lines: 13`.
- Trace: baseline `2 failed, 2 passed`. The edit replaced the substring test
  with `form in low.split()`, so whitespace-separated words pass but a word
  followed by punctuation ("whitefish.", "pepper.") no longer matches; the
  hidden suite kept 2 failures. The repair was rejected with
  `ValueError: edit produced no change`.
- Failure mode: partial fix that ignores punctuation instead of a whole-word
  match.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: the reference fix (word-boundary regex over the
  existing `_word_forms`) was applied to `src/atomzero/instruction_check.py`,
  and regression test `test_instruction_check_contains_all_matches_whole_words`
  was added to `tests/test_real_issue_regressions.py`.
- Real-issue tally after v126: **66/104** (v125 66/103, v126 0/1).

Artifacts: `data/cava_selfmaint_v126/results/`.
