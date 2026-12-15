# RESULT: Cava Agent self-maintenance gate v17 - 1/1

Status 2026-12-15: the pre-registered v17 real-issue gate observed **1/1**, the
**real fix passes** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V17.md`). The
hidden tests failed 3/4 on the base and passed 4/4 with the reference fix;
product scoreboard tests passed 34/34. The 14B model produced a passing,
non-truncated function replacement in one edit. No capability, benchmark or
ASI/RSI claim follows.

## Protocol

- Base commit: `b262db25`; one detached worktree under `tmp/cava_gate_v17/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=1280`,
  `--replace`, contract/shape guards and `--preserve` collateral guards for
  `green`, `weights_changed` and `content_free_scoreboard_v1`.
- Model: Qwen2.5-Coder-14B-Instruct, 4-bit NF4, temperature 0, fresh pinggy
  tunnel; preflight returned `OK`.
- Reference proof: hidden tests **3 failed, 1 passed** on the base;
  **4 passed** after `reference_patch.py`; `tests/test_scoreboard.py`
  **34 passed**.
- Wall time: **117.7 s**; model calls: 2 (plan + one edit); one run only.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V17-T1 scoreboard chronological ordering | pass | 2 | 107.6 s | none |

The first edit applied and passed the shape and `--preserve` guards; all four
hidden tests passed on the first attempt, with no repair rounds.

## Model solution caveat

The 14B replacement normalized timestamps by mutating each run dict in place:

```python
for run in runs:
    run["at"] = datetime.fromisoformat(run["at"]).astimezone(timezone.utc)
```

This satisfies the frozen hidden tests, but it changes the caller's records
from strings to `datetime` objects and makes a second `summarize_runs(runs)`
call fail validation. The hidden tests did not forbid input mutation. The
pre-registered gate is therefore recorded as 1/1, but the model solution is
**not** the product fix.

## Human-reviewed product fix

The clean reference behavior (parse-only sort key, no input mutation, UTC
tie-break by `commit`) was applied to `src/atomzero/scoreboard.py` with a new
regression test `test_summary_orders_timezone_offsets_without_mutating` in
`tests/test_scoreboard.py` that also checks non-mutation and idempotence.

## Decision

- Record 1/1 as the v17 result; real-issue tally is now **6/12**.
- Do not reuse this task after changing the agent/model.
- The 1280-token budget and task-graph prompt continue to produce applicable
  edits; next gate should add a hidden test for input non-mutation/purity on a
  fresh issue so this failure mode is caught during the gate itself.
- `--require-changed-returns` is unit-tested in `tests/test_guards.py`; it was
  not applied here because V17-T1 is an ordering-key fix, not a return-path
  change. It remains available for sibling-branch defects.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v17/results/summary.json`
- `data/cava_selfmaint_v17/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v17/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v17/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v17/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v17/run_gate.py`
