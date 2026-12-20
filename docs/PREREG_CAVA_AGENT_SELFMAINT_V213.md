# Pre-registration: Cava Agent self-maintenance gate v213

Frozen 2026-12-20, before the v213 hidden test package is committed and
before any run. v1-v212 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `1fdf096a` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/weekly_reports.py:WeeklyReportArchive._load:last_return`
  (single "return [item ...]" statement, line 54).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_weekly_reports_load_entry_validation_t1.py` before
  the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### WeeklyReportArchive._load silently drops malformed entries

`_load` filters the index list with `isinstance(item, dict)`, silently
discarding non-object entries instead of rejecting the corrupt index.

`WeeklyReportArchive._load` must reject any non-object entry in the index list
with `WeeklyReportError` (without modifying the file) while preserving loading
of valid object entries, BOM/object-shape tolerance, empty/missing index
handling, and invalid-JSON rejection.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
