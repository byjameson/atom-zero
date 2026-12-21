# Pre-registration: Cava Agent self-maintenance gate v261

Frozen 2026-12-21, before the v261 hidden test package is committed and
before any run. v1-v258 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `e5bd6176` (product HEAD before this package).
- Selector: `--replace-region src/atomzero/accepted_tools.py:load_tools:lines:114:116`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_accepted_tools_load_tools_entries_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### accepted_tools.load_tools mishandles malformed tools payloads

`load_tools` iterates `payload.get("tools", [])` without container/entry
validation, crashing raw or silently returning `{}` on malformed tools.

`load_tools` must reject a malformed tools container that is not a list and
any non-object tools entry with AcceptedToolError, while preserving valid tool
loading/execution/routing, duplicate rejection, hash and required-field
validation, and non-object top-level payload rejection.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
