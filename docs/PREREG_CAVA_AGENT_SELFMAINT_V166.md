# Pre-registration: Cava Agent self-maintenance gate v166

Frozen 2026-12-18, before the v166 hidden test package is committed and
before any run. v1-v165 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/routed.py:route_target:find:if any(term in low for term in SUPPORT):`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### A support word hides an explicit identity question

`route_target` in `src/atomzero/routed.py` checks the support list before the
factual and identity lists, so any feeling word wins: `"I am anxious. Who are
you?"` is routed to the base path although it explicitly asks who the
assistant is, and a four-path bundle never reaches its identity model for
such turns.

Replace the selected support branch so a turn that also matches an identity
marker is not captured by support. A support turn without an identity
question must keep routing to the base path.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
