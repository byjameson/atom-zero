# Pre-registration: Cava Agent harness gate v42

Frozen 2026-12-15, before the v42 hidden tests are authored and before any v42
run. This is a **harness self-maintenance** gate: the 14B agent must make
`extract_region_block` strip `find:`-prefixed selector echoes from region
blocks so the v41 corruption cannot happen again. v1-v41 tasks are not reused.
The real-issue tally is unchanged by this gate.

## Background (found by v41)

The model pasted the selector text into its replacement block:

```python
find:tasks = json.loads(json.dumps(_open_tasks(session_data)))
find:matches = json.loads(json.dumps(sort_tasks(search_tasks(...)))
```

`find:tasks = ...` is valid Python (a variable annotation), so the block parsed
and was applied, silently breaking the function.

## Protocol

- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  one `--replace-region` target, `find:` selector, hardened parser, strict
  region semantics, bounded extra repair round, checkpoints, 600 s budget,
  preserve checks and the contract.
- Timeouts: test command 120 s, model request 240 s, two attempts, task budget
  600 s.
- Base: detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Preserve pre-check before freezing the runner: `_fenced_body`,
  `textwrap.dedent` and `ast.parse` in the old `extract_region_block` source.
- Hidden tests copied into `tests/test_cava_v42_t1.py` before the run and
  read-only. The suite covers echo stripping, an echo-only block rejection, and
  an `apply_edit` end-to-end case.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, fresh tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and the 600 s task budget. One plan call, one region edit, up
  to two repair rounds. No human repair after a task starts.

## Task

### V42-T1 region blocks keep selector-echo lines

Repair the body extraction inside `extract_region_block` in
`research/cava_function_agent.py`
(`find:body = textwrap.dedent(`).

Required behavior:

- Lines whose stripped form starts with `find:` are removed from a region
  block before parsing (they are selector echoes, not code).
- A block that contains only echo lines raises `ValueError` (empty region
  block) instead of applying an empty/annotation statement.
- Legitimate statement blocks (including `return`, dict comprehensions and
  annotations that do not start with `find:`) are unchanged.
- Only the body-extraction statement changes; the nested-fence handling,
  parse check and full-function rejection stay.

## Task-specific repair contract (also passed via `--contract`)

- Exact failing assertion: `extract_region_block("```python\nfind:x = 1\n"
  "return item\n```")` currently returns both lines; it must return
  `return item`. Echo-only input must raise `ValueError`.
- Filter echo lines before `ast.parse`; keep `_fenced_body`, `textwrap.dedent`
  and the empty check.
- Replace only the `body = textwrap.dedent(...)` assignment. Returning the
  current statement unchanged does not fix the failing assertions.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the harness fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
