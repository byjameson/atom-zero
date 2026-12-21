# RESULT: Cava Agent self-maintenance gate v246 - 0/1

Status 2026-12-21: v246 failed **0/1** in the bounded unattended session on
the live fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel.
The first model edit appended the user turn and trimmed with
`messages = messages[-12:]` before the reply, which fixed most hidden tests
but left the seventh model call with a 12-message window starting on an
assistant turn; hidden improved from baseline 4 passed / 4 failed to 7 passed
/ 1 failed (`diff_lines: 19`). The repair round returned the same body,
rejected with `ValueError: edit produced no change`; final hidden stayed 7
passed / 1 failed. The real reference fix is applied to the product. No
capability claim follows.

- Base commit: `380c1887` (package commit `094e3cfe`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 4 failed / 4 passed,
  reference hidden 8 passed, selector resolved `(74, 81)` 8 lines, targeted
  `tests/test_hf_chat.py` 3 passed before hidden append).
- Selector: `--replace-region src/atomzero/hf_chat.py:main:lines:74:81` (append
  user -> reply -> append assistant -> trim block). Contract: `hf_chat.main`
  must trim interactive history so every `backend.chat` call receives at most
  12 messages, preserving the latest user turn and alternating roles, while
  keeping prompt mode, short conversations, exit and EOF behavior unchanged.
- Hidden tests: 8 collected tests in
  `data/cava_selfmaint_v246/hidden/test_t1.py` (REPL history <=12 on turns
  7/8/9; drops oldest pair before seventh call keeping latest user/alternating
  roles; controls prompt mode single call, short REPL turns, exit before
  input, EOF exit).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://nested-working-vintage-bases.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (endpoint already warm).
- Wall time: task 207.0 s; wall 222.8 s; model calls 3, edit steps 2,
  `diff_lines: 19`; errors `["ValueError: edit produced no change"]`.
- Trace: baseline `4 passed, 4 failed`; plan; first raw 339 chars appended
  user + `messages[-12:]` before reply -> hidden `7 passed, 1 failed`
  (`test_repl_drops_oldest_pair_before_seventh_model_call`); repair raw 560
  chars same body rejected no-change; final hidden `7 passed, 1 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (trim before reply to `messages[-11:]` when
  `len(messages) > 11`, then append assistant and trim >12) is applied to
  `src/atomzero/hf_chat.py`; hidden tests placed in NEW separate file
  `tests/test_hf_chat_history_cap.py` because existing
  `tests/test_hf_chat.py` defines its own `FakeBackend` class (collision
  avoided); targeted `tests/test_hf_chat.py tests/test_hf_chat_history_cap.py`
  **11 passed**.
- Real-issue tally after v246: **111/224** (v245 111/223, v246 0/1).

Artifacts: `data/cava_selfmaint_v246/results/`.
