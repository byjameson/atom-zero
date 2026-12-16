# RESULT: Cava Agent self-maintenance gate v131 - 0/1

Status 2026-12-16: v131 failed **0/1** in the VPS-relayed bounded unattended
session (v130-v131; `threshold 0`, `max-failures 2`). Model failure with two
empty region blocks; task consumed, not reusable. No capability claim follows.

- Base commit: `03d21a41`; `gate_loop --validate` reported `verdict: ok`
  before the run (base_passed false, reference_passed true).
- Selector:
  `src/atomzero/chat_human.py:ChatHuman.respond:find:reply = "I will remember that."`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v131/hidden/test_t1.py` (2 tests: fact plus question is
  answered, plain fact is still acknowledged).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 279.2 s, gate 285.2 s; model calls 3, edit steps 2,
  `diff_lines: 0`.
- Trace: baseline `1 failed, 1 passed`. Both the edit and the repair request
  were rejected with `ValueError: empty region block`, so no region was
  applied and the hidden suite stayed at `1 failed, 1 passed`.
- Failure mode: repeated empty region block.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: the reference fix (acknowledge a plain fact,
  but answer a fact-bearing question through `self._generate`) was applied to
  `src/atomzero/chat_human.py`, and regression test
  `test_chat_human_fact_with_question_gets_an_answer` was added to
  `tests/test_real_issue_regressions.py`.
- Real-issue tally after v131: **67/109** (v130 67/108, v131 0/1).

Artifacts: `data/cava_selfmaint_v131/results/`.
