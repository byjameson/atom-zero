# Pre-registration: Cava Agent self-maintenance gate v84

Frozen 2026-12-16, before the v84 hidden test package is committed and before any
run. v1-v83 tasks are not reused. This is a **single-region timestamp
normalization** gate on `src/atomzero/weekly_reports.py`
`WeeklyReportArchive.list`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the timestamp audit and issue_finder branch
(`research/issue_finder.py`).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client
  (server memory cap applies), strict region semantics, bounded repair rounds,
  600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector:
  `src/atomzero/weekly_reports.py:WeeklyReportArchive.list:find:return (size, str(entry.get("exported_at", "")))`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, bounded repair round(s) per agent budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### weekly_reports.py `list` largest order ties equal-size entries by UTC instant

`WeeklyReportArchive.list` in `src/atomzero/weekly_reports.py` sorts
`order="largest"` entries by `(size_bytes, str(exported_at))`. Equal-size
entries tie-break lexically on the raw timestamp string instead of by UTC
instant, so valid ISO timestamps with offsets, trailing Z/z or fractional
seconds sort in the wrong order.

Required behavior:

- In `WeeklyReportArchive.list`'s `sort_key`, when `order == "largest"`,
  parse `exported_at` as a full ISO datetime after normalizing trailing Z/z to
  `+00:00`, accept offsets and fractional seconds, treat naive values as UTC,
  map missing/invalid values before valid timestamps (`-inf`), and return
  `(size, moment.timestamp())`.
- Keep `size_bytes` as the primary descending key and return
  `(size, float("-inf"))` for invalid timestamps.
- Replace only the `return (size, str(entry.get("exported_at", "")))`
  statement in the `largest` branch.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
