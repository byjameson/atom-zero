# Pre-registration: Cava Agent self-maintenance gate v142

Frozen 2026-12-16, before the v142 hidden test package is committed and
before any run. v1-v141 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/weekly_reports.py:WeeklyReportArchive.markdown:find:except OSError as exc:`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### markdown leaks UnicodeDecodeError for a non-UTF-8 report file

`WeeklyReportArchive.markdown` in `src/atomzero/weekly_reports.py` reads the
indexed report file with `read_text(encoding="utf-8-sig")` and only converts
`OSError` into `WeeklyReportError`. A report file that is not valid UTF-8 (for
example a file saved as UTF-16 or a binary export) makes the read raise
`UnicodeDecodeError`, which escapes as an internal traceback instead of the
module's own error.

Replace the selected `try/except` statement so a decoding failure is reported
as `WeeklyReportError` with the same message, while a UTF-8 report keeps
returning `(entry, text)` unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
