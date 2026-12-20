# Pre-registration: Cava Agent self-maintenance gate v226

Frozen 2026-12-21, before the v226 hidden test package is committed and
before any run. v1-v225 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `938aa457` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/adapter_candidates.py:promote_candidate:lines:894:905` (the
  exact-match threshold block).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_adapter_promote_gate_thresholds_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### adapter_candidates.promote_candidate ignores key-copy gate thresholds

`promote_candidate` checks only exact-match rates with raw float comparison
and ignores key-copy rate thresholds, accepting NaN/out-of-range/missing/below
threshold values and writing the active registry.

`promote_candidate` must validate both exact-match and key-copy rate
thresholds/values as finite numbers in `[0,1]`, rejecting non-finite/
out-of-range/missing/below-threshold values with `ValueError` without writing
the active registry, while preserving optional thresholds, boundary equality,
existing gate checks, and valid promotion records.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
