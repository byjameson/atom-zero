# Pre-registration: Cava Agent self-maintenance gate v78

Frozen 2026-12-16, before the v78 hidden test package is committed and before any
run. v1-v77 tasks are not reused. This is a **single-region timestamp
normalization** gate on `src/atomzero/weekly_reports.py`
`WeeklyReportArchive._keep_split`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the read-only timestamp audit flagged by the timestamp
finder branch (`research/timestamp_finder.py`, benchmark 5/5 recall on known
fixes).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048`, strict region
  semantics, bounded repair round, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `find:key=lambda item: str(item.get("exported_at"`.
- Hidden tests copied into `tests/test_cava_v78_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, up to one repair round.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### weekly_reports.py `_keep_split` orders stored reports by the raw `exported_at` string in `sort_key` instead of by UTC instant

Repair `WeeklyReportArchive._keep_split` in `src/atomzero/weekly_reports.py`.

Current defect: `_keep_split` sorts reports by `str(item.get("exported_at", ""))`
lexically, so offset/Z/fractional timestamps are not ordered by UTC instant and
missing/invalid timestamps are not consistently treated as oldest.

Required behavior:

- Sort stored reports in `_keep_split` for `keep`/`keep_preview` by the UTC
  instant parsed from `exported_at`: normalize trailing `Z`/`z`, accept
  offsets and fractional seconds, treat naive values as UTC, and map missing
  or invalid values before valid ones so they are removed first.
- Keep canonical naive timestamps and the `(kept, removed)` return shape
  working.
- Replace only the `ordered = sorted(...)` statement in `_keep_split`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
