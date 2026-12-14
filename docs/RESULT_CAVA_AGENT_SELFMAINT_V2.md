# RESULT: Cava Agent self-maintenance gate v2 - 2/6

Status 2026-12-14: the constrained plan + per-function rewrite agent observed
**2/6**, the pre-registered **minimal** band
(`docs/PREREG_CAVA_AGENT_SELFMAINT_V2.md`). This is a clean v2 run: the tasks
were pre-registered before their tests were written, the hidden tests were
validated against reference patches (16/16), and the agent was frozen before
the run. No capability, benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `f63a557`; six detached worktrees under `tmp/cava_gate_v2/`.
- Agent: `research/cava_function_agent.py` (deterministic targets, one plan
  call, one complete function/method per edit, tests decide).
- Model: Qwen2.5-Coder-7B-Instruct, temperature 0, stable pinggy SSH tunnel,
  no task retries.
- Hidden tests copied into `tests/test_cava_v2_<task>.py`; tests read-only.
- Reference validation before the run: all six hidden test files, **16 passed**
  with `data/cava_selfmaint_v2/reference_patch.py`.
- Wall time: **1092 s** (18.2 min).

## Results

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V2-T1 tool manifest | **pass** | 2 | 58 s | 3/3 tests |
| V2-T2 check breakdown | **fail** | 7 | 221 s | 2/3; `check_breakdown({"checks": []})` did not raise |
| V2-T3 memory summary | **fail** | 13 | 287 s | 2/3; `type_totals` missing the `preference` key |
| V2-T4 sandbox wall clock | **fail** | 7 | 270 s | 2/3; timeout `wall_seconds` was `int` 1, not `float` |
| V2-T5 upcoming task | **fail** | 7 | 177 s | 2/3; wrong ordering and `UnboundLocalError` in `upcoming_task` |
| V2-T6 claim ids export | **pass** | 2 | 54 s | 2/2 tests |

Aggregate: **2/6** (minimal band). T1 and T6 each passed with one plan call and
one edit call.

## Protocol note

The pre-registration caps a task at 12 model calls. V2-T3 used 13
(one plan, two edits, four repair-model calls because two targets each get a
repair pass). It failed the same way regardless; the overrun is recorded rather
than hidden. The other tasks stayed at 7 or fewer calls.

## Failure analysis

- The constrained harness fixed the v1 free-form failures: no module rewrites,
  no duplicate patches, and both additive tasks passed first try.
- The remaining wall is 7B attention to edge cases: an empty-input `ValueError`
  (T2), a fifth record type (T3), a float type (T4), and a local variable
  (T5). Each failed task had two of three tests passing.
- Repair did not recover these: the model often returned the same body, which
  the harness correctly rejected as unchanged.

## Comparison with v1

| gate | agent | result |
|---|---|---:|
| v1 | free-form JSON tool loop | 1/6 diagnostic |
| v2 | constrained plan + per-function rewrite | **2/6** |

The constrained pipeline doubles the score on fresh tasks, but 2/6 is still
minimal. It is a better control surface, not a capable repo engineer.

## Decision

- Record 2/6 as the v2 result; no capability claim.
- Do not reuse these six tasks for a later claim after changing the agent.
- Next branch: stronger code model for the per-function rewrite (or a second
  model for repair), plus a per-edit assertion check so a target is not
  accepted until its own tests pass. Do not add more exact-skill domains.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v2/results/summary.json`
- `data/cava_selfmaint_v2/results/<task>/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden tests: `data/cava_selfmaint_v2/hidden/`
- Reference: `data/cava_selfmaint_v2/reference_patch.py`
- Runner: `data/cava_selfmaint_v2/run_gate.py`
