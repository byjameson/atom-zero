# Pre-registration: Cava Agent self-maintenance gate v22

Frozen 2026-12-15, before the v22 hidden tests are authored and before any v22
run. v1-v21 tasks are not reused. This is a focused **real-issue** gate on a
long function (`adapter_candidates.promote_candidate`) using a single **region
edit** (`stmt:24`) with the 14B teacher, `MAX_NEW=2048`, retry handling, the
task-specific contract, and a purity test.

## Protocol

- Agent: `research/cava_function_agent.py` with the task graph prompt layer,
  `MAX_NEW=2048`, `--replace-region`, AST/shape guards, `--preserve`,
  `--contract`, and `MODEL_ATTEMPTS=3` with bounded backoff on transient HTTP
  errors.
- Base: a detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Hidden tests copied into `tests/test_cava_v22_<task>.py` before the run and
  read-only. The hidden suite includes a purity test that snapshots the
  candidate and gate mappings and checks they are unchanged after promotion.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, a **fresh** pinggy tunnel started immediately before this
  run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and 15 minutes per task. One plan call, one edit per target,
  at most two targeted repair rounds. No human repair after a task starts.

## Task

### V22-T1 adapter promotion datetime stamp is not JSON serializable

Repair the `stamp` statement (top-level statement 24, line 926) of
`promote_candidate(...)` in `src/atomzero/adapter_candidates.py` using a
region edit.

Current defect: `stamp = now or time.strftime("%Y-%m-%dT%H:%M:%SZ",
time.gmtime())` preserves a `datetime` object when the caller passes
`now=datetime(...)`. The returned and written `promoted_at` is a `datetime`,
and `json.dumps(record)` fails with
`TypeError: Object of type datetime is not JSON serializable`.

Required behavior:

- With `now=datetime(2026, 12, 15, 10, 0)`: promotion succeeds, the returned
  `promoted_at` is `"2026-12-15T10:00:00Z"`, and the active-adapter JSON file
  contains the same string.
- With a string `now`, keep that exact string; with `now=None`, keep the
  current `time.gmtime` `%Y-%m-%dT%H:%M:%SZ` behavior and return a string.
- Gate validation, required reasons, candidate id checks, `previous`
  preservation, output keys and the written record structure remain
  unchanged.
- The function must be pure with respect to the candidate and gate inputs: no
  mutation of either mapping.
- Replace only the selected statement region; keep the function signature and
  return shape. Do not change other functions.

The V22-T1 change is a statement-region fix, so the branch-coverage guard is
not applied; `--preserve` is applied for `weights_changed`, `promoted_at` and
`candidate_id`.

## Task-specific repair contract (also passed via `--contract`)

- Exact failing assertion: calling `promote_candidate(candidate, gate,
  adapter_dir, active_file, now=datetime(2026, 12, 15, 10, 0))` must not raise
  TypeError; it must return `promoted_at == "2026-12-15T10:00:00Z"` and write
  that string into the active JSON file.
- The returned and stored `promoted_at` must always be a string: format a
  datetime-like value with `%Y-%m-%dT%H:%M:%SZ`, pass through a string
  unchanged, and use `time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())` when
  `now` is falsy.
- Only replace the `stamp` statement; do not alter gate validation, record
  keys, `previous` handling, writes, or other functions.
- Do not mutate the candidate or gate mappings. Returning the current
  statement unchanged does not fix the failing assertions.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
