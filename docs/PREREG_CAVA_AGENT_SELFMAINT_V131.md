# Pre-registration: Cava Agent self-maintenance gate v131

Frozen 2026-12-16, before the v131 hidden test package is committed and
before any run. v1-v130 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/chat_human.py:ChatHuman.respond:find:reply = "I will remember that."`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### A message that states a fact and asks a question only gets an acknowledgement

In `ChatHuman.respond` (`src/atomzero/chat_human.py`) the `elif extracted:`
branch runs before the document/generation fallback. Any message that contains
a fact pattern ("my name is ...", "I like ...", "remember that ...") is stored
and answered with "I will remember that.", even when the same message also asks
a question. For example "My name is Ali, what is the capital of France?"
stores the name but never answers the question.

Replace the selected `reply = "I will remember that."` statement so a plain
fact statement keeps the acknowledgement, while a message that also looks like
a question is answered through the available generator after the fact is
stored.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
