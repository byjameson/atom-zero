# Pre-registration: Cava Agent self-maintenance gate v75

Frozen 2026-12-16, before the v75 hidden test package is committed and before any
run. v1-v74 tasks are not reused. This is a **single-region timestamp
normalization** gate on `src/atomzero/weekly_reports.py` `WeeklyReportArchive.list`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the read-only timestamp audit flagged by the timestamp
finder branch (`research/timestamp_finder.py`, benchmark 5/5 recall on known
fixes).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048`, strict region
  semantics, bounded repair round, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `find:return str(entry.get("exported_at"`.
- Hidden tests copied into `tests/test_cava_v75_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, up to two repair rounds.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### weekly_reports.py `WeeklyReportArchive.list` sorts entries lexically by the raw `exported_at` string in `sort_key`

Repair `WeeklyReportArchive.list` in `src/atomzero/weekly_reports.py`.

Current defect: weekly_reports.py `WeeklyReportArchive.list` sorts entries lexically by the raw `exported_at` string in `sort_key`, so offset and fractional ISO values produce the wrong newest/oldest order.

Required behavior:

- Sort entries for order='newest' and order='oldest' by the UTC instant parsed from exported_at: normalize trailing Z/z, accept offsets and fractional seconds, treat naive values as UTC, and map missing/invalid values before valid ones.
- Keep the largest order by size and canonical naive timestamps working.
- Replace only the return str(entry.get('exported_at', '')) statement in the list sort_key.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
