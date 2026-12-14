# RESULT: Cava Agent self-maintenance gate v7 - 6/6

Status 2026-12-14: the pre-registered v7 run observed **6/6**, the
**strong** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V7.md`). The hidden tests
passed 12/12 against the reference patch, the endpoint preflight passed, and
the agent was frozen before the run. No capability, benchmark or ASI/RSI claim
follows; the task set is additive helper work, not a general repo-agent test.

## Protocol

- Base commit: `e8dcf2dc`; six detached worktrees under `tmp/cava_gate_v7/`.
- Agent: `research/cava_function_agent.py` with focused test selection,
  previous-body repair feedback, no-change rejection, `--require` contract
  checks and the required-helper source block.
- Model: Qwen2.5-Coder-7B-Instruct, 4-bit NF4, Kaggle T4 x2, temperature 0,
  **fresh** pinggy tunnel.
- Preflight: `/health` and a short `/generate` returned `OK` before the first
  task.
- Hidden tests copied into `tests/test_cava_v7_<task>.py`; read-only.
- Reference validation: **12 passed** with
  `data/cava_selfmaint_v7/reference_patch.py` at `e8dcf2dc`.
- Wall time: **368.8 s** (6.1 min). Total model calls: 16. One run only.

## Results

| task | result | calls | time | notes |
|---|---|---:|---:|---|
| V7-T1 ranked values | **pass** | 2 | 44.2 s | `rank_tasks` helper source used correctly |
| V7-T2 superseded values | **pass** | 4 | 66.8 s | 2 no-fence replies, third edit passed |
| V7-T3 hit titles | **pass** | 2 | 47.9 s | first edit |
| V7-T4 claim count | **pass** | 2 | 43.5 s | first edit |
| V7-T5 names by status | **pass** | 2 | 42.5 s | first edit |
| V7-T6 event texts | **pass** | 4 | 66.8 s | 2 no-fence replies, third edit passed |

Aggregate: **6/6** (strong band).

## Analysis

- **Helper context worked:** T1 required `rank_tasks(` and the prompt included
  the helper's source. The model wrote
  `scored_records = rank_tasks(records)` and mapped `record["value"]`, passing
  2/2 on the first edit. This is the same mechanism that fixed v6 T3 in the
  dev diagnostic (`docs/DEV_CAVA_V7_HELPER_CONTEXT.md`).
- **No-fence replies remain the main harness cost:** T2 and T6 each spent two
  edits on replies without a fenced block, then passed on the third. The
  unfenced fallback did not catch those replies.
- No endpoint failures: the fresh tunnel and preflight covered the 6.1-minute
  run.

## Comparison

| gate | agent | result |
|---|---|---:|
| v1 | free-form JSON tool loop | 1/6 diagnostic |
| v2 | constrained plan + rewrite | 2/6 minimal |
| v3 | constrained + targeted repair | 3/6 meaningful |
| v4 | + class focus, method insertion, safe imports | 4/6 meaningful |
| v5 | + focused tests, previous body, no-change guard | 1/6 blocker (tunnel cut) |
| v6 | + `--require`, fresh-tunnel preflight | 5/6 strong |
| v7 | + required-helper source block | **6/6 strong** |

The score is the best observed, but it is **not** a general repo-agent or ASI
claim: all six tasks are small additive helpers with focused tests. The next
gate must use harder, non-reused work (multi-file edits, replacement of
existing functions, or a real Atom Zero issue) to avoid gate inflation.

## Decision

- Record 6/6 as the v7 result; no capability claim.
- Do not reuse these six tasks for a later claim after changing the agent.
- Next (v8, new prereg): harder tasks, preferably one real Atom Zero issue with
  regression tests; keep the fresh-tunnel preflight and required-helper block.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v7/results/summary.json`
- `data/cava_selfmaint_v7/results/<task>/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden tests: `data/cava_selfmaint_v7/hidden/`
- Reference: `data/cava_selfmaint_v7/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v7/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v7/run_gate.py`
