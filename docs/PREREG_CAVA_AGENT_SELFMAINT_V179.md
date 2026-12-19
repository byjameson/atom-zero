# Pre-registration: Cava Agent self-maintenance gate v179

Frozen 2026-12-19, before the v179 hidden test package is committed and
before any run. v1-v178 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/contradictions.py:compare_sources`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### compare_sources all-sources max_claims slice starves later sources

`compare_sources` in `src/atomzero/contradictions.py` concatenates claims from
all candidate sources in sorted order, then applies one global
`right_claims[:max_claims]` slice. Later sources get no claims at all, so a
genuine conflict with a source sorted after the cutoff is silently missed
while `summary.sources_compared` still counts every source.

Apply `max_claims` per candidate source in all-sources mode (consistent with
the per-source cap used for the explicit `against` source and left claims), so
late candidates are compared and genuine conflicts are reported; explicit
`against` comparisons and source counts must keep working.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
