# Pre-registration: Cava Agent self-maintenance gate v224

Frozen 2026-12-21, before the v224 hidden test package is committed and
before any run. v1-v223 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `affc41d9` (the prereg commit that adds this
  package).
- Selector: `--replace src/atomzero/evaluation.py:archive_report` (complete
  top-level function, lines 169-210).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_evaluation_archive_ok_boolean_validation_t1.py` before
  the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### evaluation.archive_report coerces non-boolean ok flags

`archive_report` uses `bool(...)` for `report.ok` and each check's `ok`,
accepting non-boolean values and archiving wrong success flags.

`archive_report` must reject non-boolean `report.ok` and
`report.checks[i].ok` values with `ValueError` instead of `bool()` coercion,
while preserving boolean values, missing-field default `False`, derived
counts, timestamp/ID behavior, and content stripping.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
