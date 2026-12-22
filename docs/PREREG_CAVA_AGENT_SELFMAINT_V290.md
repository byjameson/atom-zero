# Pre-registration: Cava Agent self-maintenance gate v290

Frozen 2026-12-22, before the v290 hidden test package is committed and before
any run. v1-v288 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-27 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `bbaa6a17`.
- Selector: `--replace-region src/atomzero/weekly_reports.py:WeeklyReportArchive.__init__:lines:31:34`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_weekly_reports_init_max_entries_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### weekly_reports.WeeklyReportArchive.__init__ leaks OverflowError for infinite max_entries

`WeeklyReportArchive.__init__` catches `(TypeError, ValueError)` around the `int(max_entries)` clamp, but `float("inf")`/`float("-inf")` raise `OverflowError` from `int()`, crashing archive construction instead of falling back to the documented default 50.

`WeeklyReportArchive.__init__` must catch `OverflowError` together with `TypeError`/`ValueError` and use default 50, preserving valid clamping 1..500, huge-int clamp to 500, other invalid fallbacks, and record/list/count behavior.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
