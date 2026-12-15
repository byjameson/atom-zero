# Pre-registration: Cava Agent self-maintenance gate v23

Frozen 2026-12-15, before the v23 hidden tests are authored and before any v23
run. v1-v22 tasks are not reused. This is a focused **real-issue** gate on a
long method (`WeeklyReportArchive.record`) using a single **region edit**
(`stmt:5`) with the 14B teacher, `MAX_NEW=2048`, retry handling, the fixed
explicit-target selection and region import visibility, the task-specific
contract, no-op guard, and a purity/isolation test.

## Protocol

- Agent: `research/cava_function_agent.py` with the task graph prompt layer,
  `MAX_NEW=2048`, `--replace-region`, AST/shape guards, `--preserve`,
  `--contract`, and `MODEL_ATTEMPTS=3` with bounded backoff on transient HTTP
  errors.
- Base: a detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Hidden tests copied into `tests/test_cava_v23_<task>.py` before the run and
  read-only. The hidden suite includes a purity/isolation test that snapshots
  the review mapping and checks stored metadata are not affected by later
  mutations of the caller's nested `task_counts` mapping.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, a **fresh** pinggy tunnel started immediately before this
  run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and 15 minutes per task. One plan call, one edit per target,
  at most two targeted repair rounds. No human repair after a task starts.

## Task

### V23-T1 weekly report archive aliases caller task_counts

Repair the `counts = review.get("task_counts", {})` statement (top-level
statement 5) of `WeeklyReportArchive.record(...)` in
`src/atomzero/weekly_reports.py` using a region edit.

Current defect: `record` stores and returns the caller's `task_counts` dict by
reference. Mutating `review["task_counts"]` after `record(...)` returns changes
the returned record and the archive's in-memory entry. The returned record and
stored metadata should be snapshots independent of later caller mutations.

Required behavior:

- With a `review` mapping containing `"task_counts": {"open": 1, ...}`,
  `entry = archive.record(report_path, review, exported_at=...)` returns the
  current metadata; mutating `review["task_counts"]["open"] = 99` afterwards
  must not change `entry["task_counts"]["open"]` or
  `archive.reports[0]["task_counts"]["open"]`.
- `record` itself must not mutate the review mapping.
- Existing record behavior stays unchanged: id allocation/reuse, title,
  path/name, generated/exported_at, period_days, tag, hash/size, graph counts,
  save-to-disk and max-entries trimming.
- Replace only the selected statement region; keep the method signature and
  return shape. Do not change other methods.

The V23-T1 change is a statement-region fix, so the branch-coverage guard is
not applied; `--preserve` is applied for `task_counts`, `sha256` and
`exported_at`.

## Task-specific repair contract (also passed via `--contract`)

- Exact failing assertions: after `entry = archive.record(report, review,
  exported_at=...)` with `review["task_counts"]["open"] == 1`, mutating
  `review["task_counts"]["open"] = 99` must leave both
  `entry["task_counts"]["open"] == 1` and
  `archive.reports[0]["task_counts"]["open"] == 1`.
- Copy the caller's `task_counts` mapping (at least a new dict) before placing
  it in the stored entry; preserve the existing fallback to an empty dict for
  non-mapping values.
- Only replace the `counts = review.get("task_counts", {})` statement; do not
  alter ids, title, hash/size, tags, graph counts, writes or other methods.
- Do not mutate `review`. Returning the current statement unchanged does not
  fix the failing assertions.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
