# Pre-registration: Cava Agent self-maintenance gate v147

Frozen 2026-12-16, before the v147 hidden test package is committed and
before any run. v1-v146 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/ml_safety.py:ModerationHead.load_head:find:if int(payload["dim"]) != len(weights):`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### A moderation head without a threshold crashes the hybrid safety filter

`ModerationHead.load_head` in `src/atomzero/ml_safety.py` validates the head
dimensions and category matrix but never checks the `threshold` field.
`build_safety_filter` therefore returns a `HybridSafetyFilter` for such a head,
and the first `check()` call raises `KeyError: 'threshold'`
(`score()` reads `head["threshold"]`, which is not among the exceptions the
hybrid filter falls back on).

Replace the selected dimension check so the head validation also requires a
numeric threshold in `[0, 1]`. A rejected head must produce the module's own
`ModerationModelError` path, so `build_safety_filter` falls back to the exact
rule filter; a valid head must keep building the hybrid filter.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
