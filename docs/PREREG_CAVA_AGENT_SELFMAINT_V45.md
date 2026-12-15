# Pre-registration: Cava Agent self-maintenance gate v45

Frozen 2026-12-15, before the v45 hidden tests are authored and before any v45
run. v1-v44 tasks are not reused. This is a **single-region** real-issue gate on
`jobs.JobReceipt.from_dict`: the dict comprehension copies payload values by
reference, so a caller mutating the nested `outputs` dict changes the receipt.
The issue was found by the extended `research/issue_finder.py` during the
v44-era benchmark. The 14B teacher works with `MAX_NEW=2048`, the hardened
parser, strict region semantics, bounded extra repair round, checkpoints,
600 s budget, preserve checks and a preservation contract.

## Protocol

- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  one `--replace-region` target, `find:` selector, shape/preserve guards,
  `--preserve`, `--contract`, incremental checkpoints.
- Timeouts: test command 120 s, model request 240 s, two attempts, task budget
  600 s.
- Base: detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Preserve pre-check before freezing the runner: `allowed`, `missing`,
  `values` in the old `JobReceipt.from_dict` source (verified).
- Hidden tests copied into `tests/test_cava_v45_t1.py` before the run and
  read-only. The suite mutates the payload `outputs` dict, checks purity and
  round-trip, and keeps the existing validation errors.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, fresh tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and the 600 s task budget. One plan call, one region edit, up
  to two repair rounds. No human repair after a task starts.
- The run is launched through `research/gate_loop.py --validate` then
  `--run` after the package is frozen.

## Task

### V45-T1 JobReceipt.from_dict aliases caller payload collections

Repair the nested `values = {key: value ...}` assignment inside
`JobReceipt.from_dict(...)` in `src/atomzero/jobs.py` using one region edit.

Current defect: the dict comprehension copies values by reference. A caller
who mutates `payload["outputs"]` after `from_dict` changes the receipt.

Required behavior:

- `JobReceipt` fields are independent snapshots of the payload's nested
  mutable values (`outputs`); later caller mutation must not change the
  receipt.
- Scalar values and existing required-field validation stay unchanged.
- Non-mapping/JSON-compatible values keep their current behavior; a malformed
  non-JSON payload may still raise the same construction error.
- Do not mutate the input payload.
- Replace only the `values = ...` assignment; keep the classmethod signature
  and return shape. Do not change other methods.

The V45-T1 change is a nested statement-region fix, so the branch-coverage
guard is not applied; `--preserve` is applied for `allowed`, `missing` and
`values` (all verified present in the old method). `--guard-attr copy` rejects
unguarded `.copy()` calls.

## Task-specific repair contract (also passed via `--contract`)

- Exact failing assertion: `receipt = JobReceipt.from_dict(payload)`; then
  `payload["outputs"]["out.txt"] = "c" * 64` must not change
  `receipt.outputs["out.txt"]`.
- Deep-copy the accepted payload values (for example via JSON round-trip in
  this module) while keeping `key in allowed`. Do not mutate `payload`.
- Replace only the `values = ...` assignment; do not alter required-field
  checks or dataclass construction. Returning the current statement unchanged
  does not fix the failing assertions.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
