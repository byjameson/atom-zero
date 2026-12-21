# Pre-registration: Cava Agent self-maintenance gate v240

Frozen 2026-12-21, before the v240 hidden test package is committed and
before any run. v1-v239 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `b38e3017` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/reliability.py:summarize:lines:285:302` (per-source rounding/
  status through totals rounding/status).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_reliability_rounded_status_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### reliability.summarize status disagrees with rounded support_ratio

`summarize` rounds support_ratio for output but passes the unrounded ratio to
`_status`, so rounded values at 0.75/0.4 thresholds show contradictory status
(e.g. 0.75 `mixed`, 0.4 `weak`).

`reliability.summarize` must compute the `status` of each source and the
totals from the same rounded `support_ratio` it reports, so a displayed ratio
at or above 0.75 is `reliable` and at or above 0.4 is `mixed` (and below
thresholds lower), while preserving exact threshold, weighted-weak and
filtering behavior.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
