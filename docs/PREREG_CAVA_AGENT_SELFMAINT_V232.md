# Pre-registration: Cava Agent self-maintenance gate v232

Frozen 2026-12-21, before the v232 hidden test package is committed and
before any run. v1-v231 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `b0ba2f5c` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/claims.py:link_evidence:lines:143:147` (threshold try/float/
  except/clamp block).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_claims_link_evidence_finite_threshold_t1.py` before the
  run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### claims.link_evidence clamps non-finite min_coverage instead of fallback

`link_evidence` accepts `float(min_coverage)` for NaN/Infinity and clamps it to
0.0/1.0 instead of falling back to `DEFAULT_MIN_COVERAGE`, flipping evidence
status.

`link_evidence` must fall back to `DEFAULT_MIN_COVERAGE` for non-finite
`min_coverage` values (NaN/Infinity) while preserving valid finite threshold
clamping and supported/weak/unsupported behavior.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
