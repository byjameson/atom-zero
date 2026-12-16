# Pre-registration: Cava Agent self-maintenance gate v132

Frozen 2026-12-16, before the v132 hidden test package is committed and
before any run. v1-v131 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/chat_human.py:ChatHuman.respond:find:reply = "You are welcome."`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### "Thank you" plus a question only gets the polite reply

In `ChatHuman.respond` (`src/atomzero/chat_human.py`) the
`elif "thank you" in low:` branch matches any message containing the phrase,
including one that also asks a question. "Thank you! What is the capital of
France?" is answered with "You are welcome." and the question is never sent to
the document search or the generator.

Replace the selected `reply = "You are welcome."` statement so a plain
thank-you keeps the polite reply, while a message that also looks like a
question is answered through the available generator.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
