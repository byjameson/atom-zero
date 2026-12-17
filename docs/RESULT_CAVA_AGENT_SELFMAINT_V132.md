# RESULT: Cava Agent self-maintenance gate v132 - 1/1

Status 2026-12-17: v132 passed **1/1** in the VPS-relayed bounded unattended
session (v132-v150; `threshold 0`, `max-failures 2`). The real fix passed. No
capability claim follows.

- Base commit: `8a9eb4d1`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector:
  `src/atomzero/chat_human.py:ChatHuman.respond:find:reply = "You are welcome."`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v132/hidden/test_t1.py` (2 tests: thank-you plus
  question is answered, plain thank-you stays polite).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 109.6 s; model calls 2, edit steps 1, `diff_lines: 16`.
- Trace: baseline `1 failed, 1 passed`. The edit made the thank-you branch
  question-aware (`looks_like_question(low)` -> `self._generate(text)`),
  and the hidden suite reported `2 passed`.
- Decision: record **1/1**.
- Product fix: the same semantic change should be applied to
  `src/atomzero/chat_human.py` (the gate worktree has it; the product branch
  does not yet).
- Real-issue tally after v132: **68/110** (v131 67/109, v132 1/1).

Artifacts: `data/cava_selfmaint_v132/results/`.
