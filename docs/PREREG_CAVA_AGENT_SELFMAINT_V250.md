# Pre-registration: Cava Agent self-maintenance gate v250

Frozen 2026-12-21, before the v250 hidden test package is committed and
before any run. v1-v249 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `e2a765dd` (product HEAD before this
  package).
- Selector: `--replace-region src/atomzero/format_router.py:route_format:lines:126:133`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_format_router_refusal_precedence_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### format_router.route_format applies arithmetic before refusal checks

`route_format` runs `_NUMBER_ONLY` arithmetic before `_REFUSAL` checks, so
number-only prompts replace refusal/safety replies with a computed number.

`route_format` must return refusal/safety-filtered replies unchanged before
applying number-only arithmetic, while still computing number-only answers when
the reply is empty or non-refusal and preserving one-sentence, opener and
normal arithmetic behavior.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
