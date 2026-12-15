# Pre-registration: Cava Agent self-maintenance gate v33

Frozen 2026-12-15, before the v33 hidden tests are authored and before any v33
run. v1-v32 tasks are not reused. This is a **two-region** real-issue gate on
`tool_registry.ToolRegistry` (a list-typed nested field plus a directly
returned internal entry), using the 14B teacher, `MAX_NEW=2048`,
language-tagged nested-fence parsing, incremental checkpoints, 600 s budget,
preserve pre-checks, `--guard-attr copy`, a full-field contract and nested
list/dict purity tests. Both regions must be repaired for the suite to pass.

## Protocol

- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  two `--replace-region` targets, `find:` selector with post-edit
  assignment-name fallback, shape/preserve guards, `--preserve`,
  `--contract`, `--guard-attr copy`, incremental trace checkpoints.
- Timeouts: test command 120 s, model request 240 s, two attempts, task budget
  600 s.
- Base: detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Preserve pre-check before freezing the runner: `path` and `self.tools` in
  `ToolRegistry.list`, `return None` in `ToolRegistry.get` (verified).
- Hidden tests copied into `tests/test_cava_v33_t1.py` before the run and
  read-only. The suite mutates the returned `triggers` list and `tests` dict
  from both `list()` and `get()`, then checks the registry's internal entry.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, fresh tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and the 600 s task budget. One plan call, one edit per
  region, at most one targeted repair round per region. No human repair after
  a task starts.

## Task

### V33-T1 ToolRegistry leaks its internal entries

Two regions in `src/atomzero/tool_registry.py`:

1. `ToolRegistry.list` — `find:return [{key: value`
   The outer dict and nested `triggers` list, `tests` dict, `provenance`
   dict are aliased to the registry's internal entries. Mutating the returned
   entry changes the registry.
2. `ToolRegistry.get` — `find:return item`
   The internal entry is returned directly; mutating the result changes the
   registry.

Required behavior:

- `list()` returns fresh entries whose nested values are independent copies;
  the `path` key stays excluded; every other field (`name`, `version`,
  `description`, `code`, `code_sha256`, `triggers`, `tests`, `provenance`,
  `status`) keeps its value.
- `get(name)` returns an independent copy of the entry (or `None` when
  missing, unchanged).
- Reads never mutate the registry; `self.tools` keeps its original contents
  after callers mutate returned values.
- `save()` behavior and validation stay unchanged.
- Replace only the two `return` statements; keep method signatures, the
  `path` exclusion and the `None` fallback. Do not change other methods.

The V33-T1 change is two statement-region fixes, so the branch-coverage guard
is not applied; `--preserve` is applied for `path`/`self.tools` (list) and
`return None` (get). `--guard-attr copy` rejects unguarded `.copy()` calls.

## Task-specific repair contract (also passed via `--contract`)

- Exact failing assertions: `entry = registry.list()[0]`; then
  `entry["triggers"].append("x")` and `entry["tests"]["unit"] = "changed"`
  must not change `registry.tools[0]`; `item = registry.get("demo")`; then
  mutating `item["triggers"]`/`item["tests"]` must not change
  `registry.tools[0]`.
- Deep-copy the returned entries (for example via JSON round-trip in this
  module). Do not narrow fields, do not drop `path` exclusion, do not change
  `return None`.
- Replace only the two `return` statements. Do not mutate `self.tools` while
  reading. Returning the current statements unchanged does not fix the
  failing assertions.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
