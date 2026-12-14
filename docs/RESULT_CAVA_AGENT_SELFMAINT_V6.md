# RESULT: Cava Agent self-maintenance gate v6 - 5/6

Status 2026-12-14: the pre-registered v6 run observed **5/6**, the
**strong** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V6.md`). The hidden tests
passed 14/14 against the reference patch, the endpoint preflight passed, and
the agent was frozen before the run. No capability, benchmark or ASI/RSI claim
follows; the task set is deliberately narrow additive work.

## Protocol

- Base commit: `13184507`; six detached worktrees under `tmp/cava_gate_v6/`.
- Agent: `research/cava_function_agent.py` with focused test selection,
  previous-body repair feedback, no-change rejection and `--require` contract
  enforcement.
- Model: Qwen2.5-Coder-7B-Instruct, 4-bit NF4, Kaggle T4 x2, temperature 0,
  **fresh** pinggy tunnel.
- Preflight: `/health` and a short `/generate` returned `OK` before the first
  task; model `Qwen/Qwen2.5-Coder-7B-Instruct`.
- Hidden tests copied into `tests/test_cava_v6_<task>.py`; read-only.
- Reference validation: **14 passed** with
  `data/cava_selfmaint_v6/reference_patch.py` at `13184507`.
- Wall time: **421.6 s** (7.0 min). Total model calls: 18. One run only.

## Results

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V6-T1 due dates | **pass** | 2 | 59.2 s | 3/3 tests; `json.loads` contract used |
| V6-T2 all tags | **pass** | 4 | 66.3 s | 2/2 tests after two no-fence errors |
| V6-T3 green commits | fail | 4 | 84.3 s | `_validate` tuple unpacked as errors |
| V6-T4 status counts | **pass** | 2 | 45.7 s | 2/2 tests |
| V6-T5 hit sources | **pass** | 2 | 46.1 s | 2/2 tests |
| V6-T6 last event text | **pass** | 4 | 66.0 s | 2/2 tests after two no-fence errors |

Aggregate: **5/6** (strong band).

## Failure analysis

- **T3 (green commits):** the model called the required `_validate(runs)` but
  wrote `errors = _validate(runs)`. `_validate` returns `(errors, valid)`, so
  `errors` was a tuple and `"; ".join(errors)` raised
  `TypeError: sequence item 0: expected str instance, list found`. The
  contract check enforced that `_validate(` appeared; it did not check the
  return signature. Both repair rounds returned the same body and were
  rejected as `function body unchanged`.
- **T2 and T6:** each needed three edits because the first two model replies
  had no fenced block with the requested function. The focused hidden test and
  the unfenced fallback still allowed a later attempt to pass.
- **T1:** the `json.loads` contract was used and the JSON-string tags case
  passed, addressing the v5 T1 data-shape failure on a new task.
- No endpoint failures: preflight passed and the fresh tunnel survived the
  whole run.

## Comparison

| gate | agent | result |
|---|---|---:|
| v1 | free-form JSON tool loop | 1/6 diagnostic |
| v2 | constrained plan + rewrite | 2/6 minimal |
| v3 | constrained + targeted repair | 3/6 meaningful |
| v4 | + class focus, method insertion, safe imports | 4/6 meaningful |
| v5 | + focused tests, previous body, no-change guard | 1/6 blocker (tunnel cut) |
| v6 | + `--require` contract checks, fresh-tunnel preflight | **5/6 strong** |

The v6 score is the best observed, but it is not a general repo-agent claim:
five tasks are additive helpers with explicit, focused tests. T3 shows the
remaining gap: the model can satisfy a textual contract while misusing a
helper's return shape.

## Decision

- Record 5/6 as the v6 result; no capability claim.
- Do not reuse these six tasks for a later claim after changing the agent.
- Next (v7, new prereg): add the helper's return shape/signature to the
  focused prompt when `--require` names an existing helper; add a deterministic
  call-shape check where feasible; keep the fresh-tunnel preflight and the 7B
  endpoint. Do not reuse the v6 set.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v6/results/summary.json`
- `data/cava_selfmaint_v6/results/<task>/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden tests: `data/cava_selfmaint_v6/hidden/`
- Reference: `data/cava_selfmaint_v6/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v6/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v6/run_gate.py`
