# Pre-registration: Cava Agent self-maintenance gate v43

Frozen 2026-12-15, before the v43 hidden tests are authored and before any v43
run. v1-v42 tasks are not reused. This is a **single-region** real-issue gate on
`skills.SkillRegistry.match`: it returns the internal skill dict (including the
nested `triggers` list and `_compiled` regex list) by reference, so a caller
mutation changes the registry. The 14B teacher works with `MAX_NEW=2048`, the
hardened parser, strict region semantics, bounded extra repair round,
checkpoints, 600 s budget, preserve checks and a preservation contract.

## Protocol

- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  one `--replace-region` target, `find:` selector, shape/preserve guards,
  `--preserve`, `--contract`, incremental checkpoints.
- Timeouts: test command 120 s, model request 240 s, two attempts, task budget
  600 s.
- Base: detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Preserve pre-check before freezing the runner: `best` and `self.skills` in
  the old `match` source (verified).
- Hidden tests copied into `tests/test_cava_v43_t1.py` before the run and
  read-only. The suite mutates the returned skill and checks `registry.skills`,
  plus shape/None and matching-behavior checks.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, fresh tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and the 600 s task budget. One plan call, one region edit, up
  to two repair rounds. No human repair after a task starts.
- The run is launched through `research/gate_loop.py --validate` then
  `--run` after the package is frozen.

## Task

### V43-T1 SkillRegistry.match returns the internal skill dict

Repair the `return best` statement inside `SkillRegistry.match` in
`src/atomzero/skills.py` (`find:return best`).

Current defect: `match` returns the registry's skill dict. Mutating the result
changes `self.skills`; the nested `triggers` list is shared too.

Required behavior:

- `match(text)` returns an independent copy of the matched skill; nested
  `triggers` is a copy and `_compiled` stays a list of compiled patterns in the
  copy (do not drop keys).
- `None` for no match stays unchanged.
- Matching behavior (which skill wins) is unchanged.
- Replace only the `return best` statement; do not change the method signature
  or the loop.

The V43-T1 change is a statement-region fix, so the branch-coverage guard is
not applied; `--preserve` is applied for `best` and `self.skills`.
`--guard-attr copy` rejects unguarded `.copy()` calls.

## Task-specific repair contract (also passed via `--contract`)

- Exact failing assertion: `match = registry.match("alpha")`; then
  `match["prompt"] = "MUT"` and `match["triggers"].append("leak")` must not
  change `registry.skills[0]`.
- Deep-copy the matched skill (for example `copy.deepcopy(best)`; a JSON
  round-trip would fail on `_compiled`). Keep every key including
  `_compiled`.
- Replace only `return best`. Returning the current statement unchanged does
  not fix the failing assertions.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
