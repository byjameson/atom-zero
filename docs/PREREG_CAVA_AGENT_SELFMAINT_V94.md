# Pre-registration: Cava Agent self-maintenance gate v94

Frozen 2026-12-16, before the v94 hidden test package is committed and before
any run. v1-v93 tasks are not reused. This is a **single-region
sentence-boundary parsing** gate on `src/atomzero/recall_router.py` `_facts`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate notes.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client
  (server memory cap applies), strict region semantics, bounded repair rounds,
  600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/recall_router.py:_facts:find:facts["city"] =
  _clean(match.group(1))`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, bounded repair round(s) per agent budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### recall_router.py `_facts` city capture stops at the sentence boundary

`_CITY` in `src/atomzero/recall_router.py` allows periods, spaces and letters,
and `_facts` stores `_clean(match.group(1))` for the greedy match. When a city
is stated in a turn followed by another sentence or question on the same line
(`I live in Berlin. I like tea.` or `I live in Paris. What is my city?`), the
captured value includes the trailing text instead of stopping at the period.

Required behavior:

- In `_facts`, trim the matched city value at the first sentence boundary (a
  period followed by whitespace) before applying `_clean`.
- Keep other fact kinds, existing city phrasings and unchanged behavior
  intact.
- Replace only the `facts["city"] = _clean(match.group(1))` assignment
  statement in `_facts`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
