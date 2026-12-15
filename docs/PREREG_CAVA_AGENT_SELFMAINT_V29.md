# Pre-registration: Cava Agent self-maintenance gate v29

Frozen 2026-12-15, before the v29 hidden tests are authored and before any v29
run. v1-v28 tasks are not reused. This is a focused **real-issue** gate on a
long method (`WeeklyReportArchive.verify`) using a single nested **region edit**
(`find:item = dict(entry)`) with the 14B teacher, `MAX_NEW=2048`, incremental
trace checkpoints, a shorter task timeout, a task contract, no-op guard,
`--guard-attr copy`, and nested dict/list purity tests.

## Protocol

- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  `--replace-region` including the new `find:<substring>` selector, shape and
  preserve guards, `--preserve`, `--contract`, `--guard-attr copy`, incremental
  trace checkpoints before/after model and test steps.
- Timeouts: test command 120 s, model request 240 s, two model attempts, task
  budget 600 s (all shorter than the failed v28 900 s run).
- Base: detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Preserve pre-check before freezing the runner: `status`, `problems`,
  `sha256` all exist in the old `verify` method source.
- Hidden tests copied into `tests/test_cava_v29_<task>.py` before the run and
  read-only. The hidden suite includes purity tests for mutation of a returned
  entry's nested dict and list.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, fresh pinggy tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and the 600 s task budget. One plan call, one edit per target,
  at most one targeted repair round. No human repair after a task starts.

## Task

### V29-T1 WeeklyReportArchive.verify aliases nested entry values

Repair the nested `item = dict(entry)` statement inside `verify(...)` in
`src/atomzero/weekly_reports.py` using a single region edit.

Current defect: `verify()` builds each result entry with a shallow
`dict(entry)`. The nested `task_counts` dict (and other nested values) remains
the same object as the archive's in-memory entry, so mutating
`result["entries"][0]["task_counts"]` changes `archive.reports[...]`.

Required behavior:

- Returned verification entries are independent snapshots: mutating nested
  dicts or lists on a returned entry must not change `archive.reports`.
- A stored non-mapping `task_counts` value is preserved and must not raise
  `AttributeError`/`TypeError`.
- Existing verification status, problems, summary counts, hashes, metadata
  keys and output shape remain unchanged.
- `verify()` must not mutate the archive or index file.
- Replace only the nested `item = dict(entry)` assignment; keep the method
  signature and return shape. Do not change other methods.

The V29-T1 change is a nested statement-region fix, so the branch-coverage
guard is not applied; `--preserve` is applied for `status`, `problems` and
`sha256` (all verified present in the old method). `--guard-attr copy` rejects
unguarded `.copy()` calls.

## Task-specific repair contract (also passed via `--contract`)

- Exact failing assertion: after recording a report and calling
  `result = archive.verify()`, setting
  `result["entries"][0]["task_counts"]["open"] = 99` and appending to a nested
  list must leave the corresponding archive entry's values unchanged.
- Deep-copy each entry before adding the verification fields (for example via
  JSON round-trip in this module). Do not call `.copy()`/attribute methods on
  unchecked non-mapping values; preserve non-mapping nested values unchanged.
- Only replace the nested `item = dict(entry)` statement; do not alter status
  computation, problems, hashes, metadata or other methods. Do not mutate the
  archive.
- Returning the current statement unchanged does not fix the failing
  assertions.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
