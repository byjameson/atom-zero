# Pre-registration: Cava Agent self-maintenance gate v199

Frozen 2026-12-20, before the v199 hidden test package is committed and
before any run. v1-v198 tasks are not reused. This is a single-region gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `e28ad768` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/calibrate.py:threshold_report:lines:204:210` (complete return
  statement; top-level function).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_calibrate_threshold_precision_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### threshold_report reports a rounded threshold but evaluates acceptance with the exact float

`threshold_report` evaluates acceptance with the exact threshold float but
returns `round(float(threshold), 4)`, so reapplying the reported threshold
changes the accepted set; `recommend_threshold` / `calibrate_file` can emit a
threshold that rejects rows counted as accepted in the same report (e.g.
mapping `y=[0.0, 2/3]`, threshold 2/3 reports 0.6667 with accepted=1 but
0.6667 accepts 0 rows).

Return the exact threshold used for acceptance evaluation (`float(threshold)`
without rounding) so every reported threshold reproduces the report's
accepted, true_positive, precision, and recall when reapplied.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
