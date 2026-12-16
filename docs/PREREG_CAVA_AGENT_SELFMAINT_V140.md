# Pre-registration: Cava Agent self-maintenance gate v140

Frozen 2026-12-16, before the v140 hidden test package is committed and
before any run. v1-v139 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/accepted_tools.py:load_tools:find:tools = {}`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### load_tools crashes with AttributeError on a JSON list

`load_tools` in `src/atomzero/accepted_tools.py` parses the registry JSON and
immediately calls `payload.get("tools", [])`. When the file is valid JSON but
not an object (for example `[]` or `"x"`), this raises
`AttributeError: 'list' object has no attribute 'get'` instead of the
module's own `AcceptedToolError`. A malformed user-supplied registry therefore
surfaces as an internal traceback.

Replace the selected `tools = {}` statement so a non-object payload raises
`AcceptedToolError` with the file path, while a valid object keeps loading
tools exactly as before.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
