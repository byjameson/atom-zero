# Pre-registration: Cava Agent self-maintenance gate v119

Frozen 2026-12-16, before the v119 hidden test package is committed and
before any run. v1-v118 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/ml_safety.py:build_safety_filter:find:except (ModerationModelError, OSError, RuntimeError, ValueError):`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### build_safety_filter raises when the optional ML backend import fails

`build_safety_filter` in `src/atomzero/ml_safety.py` promises that a missing or
broken ML head falls back to the exact rule-based `SafetyFilter`. It wraps
`ModerationHead` construction, `load_head()` and the optional preflight
embedding in a `try` that catches `ModerationModelError`, `OSError`,
`RuntimeError` and `ValueError`. When the optional encoder cannot be imported
(for example `torch` is not installed), `_embed` raises `ImportError` or
`ModuleNotFoundError`; neither is caught, so the function raises instead of
returning the rules filter. This breaks the documented opt-in behavior on
installs without the optional ML dependencies.

Add `ImportError` to the existing fallback exception tuple for this try block
(which also covers `ModuleNotFoundError`), so any missing/broken encoder path
returns the exact rule-based `SafetyFilter`. Keep the `prefer_ml` early return,
head construction and loading, preflight embedding, successful
`HybridSafetyFilter` return and all existing fallback cases unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
