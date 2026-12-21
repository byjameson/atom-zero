# Pre-registration: Cava Agent self-maintenance gate v272

Frozen 2026-12-22, before the v272 hidden test package is committed and before
any run. v1-v270 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `87f1f013`.
- Selector: `--replace-region src/atomzero/knowledge_graph.py:_clamp:lines:84:87`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_knowledge_graph_clamp_nonfinite_bounds_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### knowledge_graph._clamp leaks OverflowError on non-finite bounds

_clamp catches TypeError/ValueError but not OverflowError from int(inf).

`_clamp`/`build_graph` must fall back to defaults for inf/-inf bounds without OverflowError, preserving finite clamping and graph construction.
## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
