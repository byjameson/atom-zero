# RESULT: Cava Agent self-maintenance gate v5 - 1/6

Status 2026-12-14: the pre-registered v5 run observed **1/6**, the
**blocker** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V5.md`). The hidden tests
passed 13/13 against the reference patch, and the agent was frozen before the
run. Three of the six tasks were cut off by a tunnel failure; the protocol
counts a model or tunnel failure as a task failure, so the run is recorded as
1/6 with no retry. No capability, benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `d1d61f60`; six detached worktrees under `tmp/cava_gate_v5/`.
- Agent: `research/cava_function_agent.py` with focused test selection,
  previous-body repair feedback, the exact-contract block and no-change edit
  rejection.
- Model: Qwen2.5-Coder-7B-Instruct, 4-bit NF4, Kaggle T4 x2, temperature 0,
  pinggy tunnel.
- Hidden tests copied into `tests/test_cava_v5_<task>.py`; read-only.
- Reference validation: **13 passed** with
  `data/cava_selfmaint_v5/reference_patch.py` at `d1d61f60`.
- Wall time: **772.7 s** (12.9 min). Total model calls: 21. One run only.

## Results

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V5-T1 overdue tasks | fail | 4 | 99.3 s | invalid JSON-string tags; `TypeError` on `None` dates |
| V5-T2 agent overdue | fail | 10 | 206.4 s | JSON-string tags treated as a list; returned `[]` |
| V5-T3 event count | **pass** | 4 | 68.5 s | 2/2 tests after three edits |
| V5-T4 sensitive key | fail | 1 | 107.2 s | endpoint reset (`WinError 10054`) |
| V5-T5 source pages | fail | 1 | 118.5 s | endpoint reset (`WinError 10054`) |
| V5-T6 claim spans | fail | 1 | 117.2 s | endpoint reset (`WinError 10054`) |

Aggregate: **1/6** (blocker band).

## Failure analysis

- **Endpoint lifetime (T4-T6):** the pinggy tunnel was started for the v4 gate
  and reused for the v5 run. Its 60-minute free lifetime expired during T4.
  Every later model call failed with
  `RuntimeError: model request failed: [WinError 10054] ...`, and `/health`
  stopped answering after the run. These three outcomes are endpoint failures,
  not model outcomes; under the pre-registration they still count as failures.
- **T1 (overdue tasks):** the model implemented the due-date comparison but
  did not parse a JSON-encoded `tags` string. It iterated the string's
  characters and then called `min()` on `None` values, producing
  `TypeError: '<' not supported between instances of 'NoneType' and
  'NoneType'` and later `ValueError: min() arg is empty sequence`. The issue
  explicitly says `tags` may be a JSON string.
- **T2 (agent overdue):** the model added a method, but `task.get('tags', [])`
  returned the JSON string from SQLite; the method then iterated characters
  and returned `[]`. Its sort key also used the raw tags string. The final
  assertion was `[] == ['early task', 'late task']`.
- **T3 (event count):** passed 2/2 after three edits. Two attempts produced no
  fenced block; the third inserted the SQL count method.

The harness improvements were active for the whole run (focused hidden-test
content, previous rejected body in repair prompts, no-change rejection). They
did not prevent the T1/T2 data-shape errors, and they cannot compensate for a
dead endpoint. No adjusted score is claimed for the three endpoint failures.

## Comparison

| gate | agent | result |
|---|---|---:|
| v1 | free-form JSON tool loop | 1/6 diagnostic |
| v2 | constrained plan + rewrite | 2/6 minimal |
| v3 | constrained + targeted repair | 3/6 meaningful |
| v4 | + class focus, method insertion, safe imports | 4/6 meaningful |
| v5 | + focused tests, previous-body feedback, no-change guard | **1/6 blocker** |

The v5 result is not a capability regression claim: the endpoint died and the
two model-assessed tasks failed on data-shape handling. It is recorded as a
blocker, not as evidence against the v4 result.

## Decision

- Record 1/6 as the v5 result; no capability claim.
- Do not reuse these six tasks for a later claim after changing the agent.
- Next gate (v6, new prereg): start a **fresh** tunnel immediately before the
  run and verify `/health` and one generation; add a per-task preflight health
  check that aborts the whole run before the first edit if the endpoint is
  down; keep the 7B model. Do not reuse the v5 set.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v5/results/summary.json`
- `data/cava_selfmaint_v5/results/<task>/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden tests: `data/cava_selfmaint_v5/hidden/`
- Reference: `data/cava_selfmaint_v5/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v5/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v5/run_gate.py`
