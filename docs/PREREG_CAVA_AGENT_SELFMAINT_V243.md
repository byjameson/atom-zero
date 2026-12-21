# Pre-registration: Cava Agent self-maintenance gate v243

Frozen 2026-12-21, before the v243 hidden test package is committed and
before any run. v1-v242 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `b1a4b72b` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/jepa.py:ema_update:lines:185:189` (decay check + zip update
  loop).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_jepa_ema_update_shapes_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### jepa.ema_update silently skips parameters and mutates before shape errors

`ema_update` iterates with `zip`, ignoring parameter count mismatches and
mutating earlier target parameters before a shape mismatch raises.

`jepa.ema_update` must validate that target and source have identical
parameter counts and shapes before mutating target, raising `ValueError` on
mismatch while preserving valid decay updates.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
