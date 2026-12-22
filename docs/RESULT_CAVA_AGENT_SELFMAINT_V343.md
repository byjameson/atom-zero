# RESULT: Cava Agent self-maintenance gate v343 - 0/1 FAIL

Status 2026-12-23: v343 **failed 0/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). Both model/repair attempts returned
empty fenced blocks with no edit applied; hidden tests stayed at baseline. The
real reference fix is applied to the product. No capability claim follows.

- Base commit: `1ee2e576` (package commit `7fb6781d`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 8 failed, 7 passed;
  reference hidden 15 passed).
- Selector: `--replace-region src/atomzero/chat_human.py:looks_like_question:lines:212:213`.
  Contract: task `chat_human_looks_like_question_word_boundary`.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v343/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates12` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 123.6 s; wall 150.6 s; model calls 3, edit steps 2,
  `diff_lines: 0`, errors `['ValueError: empty region block',
  'ValueError: empty region block']`.
- Trace: baseline 7 passed / 8 failed; model and repair both returned empty
  fence markers with no edit; final hidden remained 7 passed / 8 failed.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/chat_human.py`; hidden
  tests placed in NEW separate file
  `tests/test_chat_human_looks_like_question_word_boundary.py`.
- Targeted tests: `tests/test_chat_human.py
  tests/test_chat_human_add_task_duplicate_id.py
  tests/test_chat_human_format_skill_count_boundary.py
  tests/test_chat_human_import_memory.py
  tests/test_chat_human_parse_due_overflow.py
  tests/test_chat_human_looks_like_question_word_boundary.py` **67 passed**
  (52 prior + 15 hidden).
- Real-issue tally after v343: **156/321** (v342 156/320, v343 0/1 fail).

Artifacts: `data/cava_selfmaint_v343/results/`.
