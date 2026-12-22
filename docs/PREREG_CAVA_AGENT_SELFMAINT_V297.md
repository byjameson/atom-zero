# Pre-registration: Cava Agent self-maintenance gate v297

Frozen 2026-12-22, before the v297 hidden test package is committed and before
any run. v1-v294 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-29 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `16691f8b`.
- Selector: `--replace-region src/atomzero/accepted_tools.py:_compile:lines:96:101`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_accepted_tools_compile_version_validation_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### accepted_tools._compile coerces or leaks raw errors on invalid tool versions

`accepted_tools._compile` uses bare `int(item.get("version", 1))`: `1.5`/`True` silently become 1, `"2"` becomes 2, while `None`, `"abc"` and `float("inf")` leak raw `TypeError`/`ValueError`/`OverflowError` through `load_tools` instead of `AcceptedToolError`.

`accepted_tools._compile` must validate `raw_version = item.get("version", 1)` is an int and not bool, otherwise raise `AcceptedToolError(f"{name}: version must be an integer")`, then store the validated integer, preserving valid versions, missing-default 1, bundled tools and existing validation.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
