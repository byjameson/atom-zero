# Pre-registration: Cava Agent self-maintenance gate v201

Frozen 2026-12-20, before the v201 hidden test package is committed and
before any run. v1-v200 tasks are not reused. This is a single-region gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `d0148506` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/skills.py:execute_skill:lines:228:229` (complete return
  statement; top-level function).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_skills_provider_empty_exception_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### skills.execute_skill reports empty-message provider exceptions as success

On provider exception, `execute_skill` returns `provider_error = str(exc)`.
For exceptions with empty text (`RuntimeError()`, `ValueError()`,
`TimeoutError()`, custom exceptions with no message), `provider_error` is
`""` even though reply says "Skill provider failed: ". `_emit` then emits
`{"ok": true, ...}` and returns 0, and `execute_chain` loses the failure in
`provider_error`.

Turn every provider generator exception into a truthy `provider_error`
(using the exception class name fallback when `str(exc)` is empty) so
`_emit`, `execute_chain`, and the skills CLI report failure, while
successful calls, templates, missing-provider fallbacks, and empty-answer
results remain unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
