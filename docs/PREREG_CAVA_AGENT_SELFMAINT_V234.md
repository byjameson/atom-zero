# Pre-registration: Cava Agent self-maintenance gate v234

Frozen 2026-12-21, before the v234 hidden test package is committed and
before any run. v1-v233 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `0143c3c6` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/web_research.py:wikipedia_research:lines:114:114` (the `api =
  f"https://{lang}.wikipedia.org/w/api.php"` line before API calls).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_wikipedia_research_limit_bounds_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### web_research.wikipedia_research accepts non-positive/invalid limit

`wikipedia_research` validates nothing before making API calls; non-positive
and bool limits still trigger HTTP calls, store a page, and return one result
due to max clamps.

`wikipedia_research` must return `[]` without HTTP requests for non-positive or
non-integer/bool `limit` while preserving valid positive limits, title ranking,
cap of 5, and extraction behavior.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
