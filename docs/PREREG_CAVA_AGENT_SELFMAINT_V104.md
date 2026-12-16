# Pre-registration: Cava Agent self-maintenance gate v104

Frozen 2026-12-16, before the v104 hidden test package is committed and before
any run. v1-v103 tasks are not reused. This is a **single-region placeholder
merge** gate on `src/atomzero/skills.py` `execute_chain`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate notes.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client
  (server memory cap applies), strict region semantics, bounded repair rounds,
  600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector:
  `src/atomzero/skills.py:execute_chain:find:if index and carry_context and not uses_previous:`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, bounded repair round(s) per agent budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### skills.py `execute_chain` replaces `{previous}` in queries

`execute_chain` in `src/atomzero/skills.py` documents that a later step query
containing `{previous}` gets that placeholder replaced with the previous reply
when `carry_context` is true. However the branch is skipped when the target
skill's prompt itself contains `{previous}` (`uses_previous` is true); the
following `elif "{previous}" in step_query` then replaces the placeholder with
the empty string. A chain step with both a `{previous}` prompt and a
`{previous}` query therefore loses the previous output in its query.

Required behavior:

- Replace the `if index and carry_context and not uses_previous:` / `elif`
  block so that when `index and carry_context` are true, a `{previous}`
  placeholder in `step_query` is replaced with `previous` even if
  `uses_previous` is true.
- Append the labelled previous-output only when `uses_previous` is false and
  the query has no placeholder.
- Preserve the no-carry behavior where `{previous}` is replaced with an empty
  string.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
