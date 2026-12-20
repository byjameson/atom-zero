# Pre-registration: Cava Agent self-maintenance gate v221

Frozen 2026-12-20, before the v221 hidden test package is committed and
before any run. v1-v220 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `ab0fc4ce` (the prereg commit that adds this
  package).
- Selector: `--replace src/atomzero/tool_registry.py:_validate_entry`
  (complete top-level function, lines 27-61).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_tool_registry_entry_type_validation_t1.py` before the
  run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### tool_registry._validate_entry coerces name/version and leaks raw errors

`_validate_entry` coerces non-string names to strings and non-integer versions
via `int()`, and lets raw `TypeError`/`ValueError` escape for invalid versions
instead of `ToolRegistryError`.

`_validate_entry`/`ToolRegistry.from_dir` must require `name` to be a string
and `version` to be a non-bool integer (raising `ToolRegistryError`
otherwise), while preserving trimming, defaults, valid entries,
status/triggers/code/hash validation, and malformed JSON/non-object rejection.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
