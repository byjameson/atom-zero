# RESULT: Cava Agent self-maintenance gate v345 - 0/1 FAIL

Status 2026-12-23: v345 **failed 0/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The first model edit replaced the target
region with placeholder-style code that regressed the hidden tests (12 failed,
3 passed vs baseline 9 failed, 6 passed); repair attempts regressed further and
one returned an empty fenced block. The real reference fix is applied to the
product. No capability claim follows.

- Base commit: `1ee2e576` (package commit `7fb6781d`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 9 failed, 6 passed;
  reference hidden 15 passed).
- Selector: `--replace-region src/atomzero/chat_human.py:_parse_list_task_filters:lines:178:186`.
  Contract: task `chat_human_list_task_priority_word_order`.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v345/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates12` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 149.4 s; wall 170.8 s; model calls 4, edit steps 2,
  `diff_lines: 39`, errors `['ValueError: empty region block']`.
- Trace: baseline 6 passed / 9 failed; first edit (39-line diff) replaced the
  priority/tag branch with placeholder-style code referencing the full text,
  giving 5 passed / 10 failed; first repair gave 3 passed / 12 failed; second
  repair returned an empty fence (`empty region block`), final 3 passed /
  12 failed. Note the model's replacement targeted `lines:178:196` in its
  trace selector, beyond the frozen `lines:178:186` region, but the executor
  applied it to the named function body.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/chat_human.py`; hidden
  tests placed in NEW separate file
  `tests/test_chat_human_list_task_priority_word_order.py`.
- Targeted tests: `tests/test_chat_human.py
  tests/test_chat_human_add_task_duplicate_id.py
  tests/test_chat_human_format_skill_count_boundary.py
  tests/test_chat_human_import_memory.py
  tests/test_chat_human_parse_due_overflow.py
  tests/test_chat_human_list_task_priority_word_order.py` **67 passed**
  (52 prior + 15 hidden).
- Real-issue tally after v345: **157/323** (v344 157/322, v345 0/1 fail).

Artifacts: `data/cava_selfmaint_v345/results/`.
