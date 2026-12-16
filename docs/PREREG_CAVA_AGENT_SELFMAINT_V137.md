# Pre-registration: Cava Agent self-maintenance gate v137

Frozen 2026-12-16, before the v137 hidden test package is committed and
before any run. v1-v136 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/chat_human.py:extract_facts:find:("name",`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### The name fact swallows the rest of the message

`extract_facts` in `src/atomzero/chat_human.py` reads the name with
`r"\bmy name is ([A-Za-z][\w .'-]{0,40})"`. The character class allows spaces
and dots, so the captured value runs past the name into following sentences or
clauses:

- "My name is Ali. I live in Paris." stores the name "Ali. I live in Paris";
- "my name is Ali and I like tea" stores the name "Ali and I like tea".

The polluted value is written into the fact memory. Replace the selected
`patterns = [...]` statement so the name stops at a sentence boundary or a
lowercase continuation, while a multi-word capitalized name such as
"Mary Jane Watson" is still kept and every other fact pattern is unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
