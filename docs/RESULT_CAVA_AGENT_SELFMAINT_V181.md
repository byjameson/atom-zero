# RESULT: Cava Agent self-maintenance gate v181 - 0/1

Status 2026-12-19: v181 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. Both model
edit attempts were rejected before editing because the selector names a class
method (`ConversationMemory._match_active`) while the region resolver only
finds module-level functions; baseline/final hidden stayed 1 passed / 1
failed. The real reference fix is applied to the product. No capability claim
follows.

- Base commit: `6a5faa52`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector: `src/atomzero/conversation_memory.py:_match_active` (class
  method; unsupported by `cava_function_agent --replace`).
- Hidden tests: 2 tests in `data/cava_selfmaint_v181/hidden/test_t1.py`
  (overlapping rule/task cancel must cancel the task, not revoke the rule;
  "Cancel that rule." must still revoke the constraint).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://nyc-lamps-bailey-thank.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 119.6 s; model calls 3, edit steps 2, `diff_lines: 0`.
- Trace: baseline `1 passed, 1 failed`; edit and repair both raised
  `ValueError: function not found: _match_active`; final hidden `1 passed,
  1 failed`. This is a packaging selector failure, not a model repair result;
  future method-level gates need a module-level helper or class-method
  selector support.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (honor explicit rule/constraint/policy or
  task target type before lexical overlap scoring in `_match_active`, restrict
  candidates to that type, fall back to the newest explicit-type candidate)
  is applied to `src/atomzero/conversation_memory.py`; the two hidden tests
  are added to `tests/test_conversation_memory.py` (31 passed; 90 passed
  across `test_conversation_memory.py`, `test_cava_agent.py` and
  `test_agent_runtime.py`).
- Real-issue tally after v181: **90/159** (v180 90/158, v181 0/1).

Artifacts: `data/cava_selfmaint_v181/results/`.
