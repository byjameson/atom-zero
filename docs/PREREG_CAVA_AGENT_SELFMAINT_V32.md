# Pre-registration: Cava Agent self-maintenance gate v32

Frozen 2026-12-15, before the v32 hidden tests are authored and before any v32
run. v1-v31 tasks are not reused. This is a focused **real-issue** gate on a
different module (`experts.ExpertManifest.from_dict`) using a single nested
**region edit** (`find:values = {key: value`) with the 14B teacher,
`MAX_NEW=2048`, language-tagged nested-fence parsing, incremental checkpoints,
600 s budget, preserve pre-checks, `--guard-attr copy`, a **full field-set**
contract and nested dict/list purity tests.

## Protocol

- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  `find:` selector with post-edit assignment-name fallback, shape/preserve
  guards, `--preserve`, `--contract`, `--guard-attr copy`, incremental trace
  checkpoints.
- Timeouts: test command 120 s, model request 240 s, two attempts, task budget
  600 s.
- Base: detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Preserve pre-check before freezing the runner: `allowed`, `missing`, `values`
  all exist in the old `from_dict` method source.
- Hidden tests copied into `tests/test_cava_v32_<task>.py` before the run and
  read-only. The hidden suite includes purity tests for mutation of the input
  payload's nested `evals`/`hardware` dicts and a full required-field check.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, fresh pinggy tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and the 600 s task budget. One plan call, one edit per target,
  at most one targeted repair round. No human repair after a task starts.

## Task

### V32-T1 ExpertManifest.from_dict aliases caller payload collections

Repair the nested `values = {key: value ...}` assignment inside
`ExpertManifest.from_dict(...)` in `src/atomzero/experts.py` using a single
region edit.

Current defect: the dict comprehension copies values by reference. A caller
who mutates `payload["evals"]` or `payload["hardware"]` after `from_dict`
changes the constructed `ExpertManifest`.

Required behavior:

- `ExpertManifest` fields are independent snapshots of the payload's nested
  mutable values (`evals`, `hardware`); later caller mutation must not change
  the manifest.
- **Every allowed field** is preserved, including `name`, `version`, `base`,
  `base_sha256`, `adapter_sha256`, `license`, `data_statement`, `author`,
  `signature` and `created_at`. Do not replace `key in allowed` with a narrow
  subset.
- Scalar values and existing required-field validation stay unchanged.
- Non-mapping/JSON-compatible values keep their current behavior; a malformed
  non-JSON payload may still raise the same construction/validation error.
- Do not mutate the input payload.
- Replace only the `values = ...` assignment; keep the classmethod signature
  and return shape. Do not change other methods.

The V32-T1 change is a nested statement-region fix, so the branch-coverage
guard is not applied; `--preserve` is applied for `allowed`, `missing` and
`values` (all verified present in the old method). `--guard-attr copy` rejects
unguarded `.copy()` calls.

## Task-specific repair contract (also passed via `--contract`)

- Exact failing assertion: given a valid full manifest payload, `manifest =
  ExpertManifest.from_dict(payload)`; then mutating `payload["evals"]` or
  `payload["hardware"]` must not change `manifest.evals`/`manifest.hardware`,
  and all required/allowed fields must remain present.
- Deep-copy the accepted payload values (for example via JSON round-trip in
  this module) while keeping `key in allowed`. Never narrow the accepted field
  set. Do not call `.copy()`/attribute methods on unchecked non-mapping values;
  preserve non-mapping values unchanged.
- Only replace the `values = ...` assignment; do not alter required-field
  checks, dataclass construction or other methods. Do not mutate `payload`.
- Returning the current statement unchanged does not fix the failing
  assertions.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
