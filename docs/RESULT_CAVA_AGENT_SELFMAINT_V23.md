# RESULT: Cava Agent self-maintenance gate v23 - 0/1

Status 2026-12-15: the pre-registered v23 real-issue gate observed **0/1**, the
**blocker** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V23.md`). The hidden tests
failed 2/4 on the base and passed 4/4 with the reference fix; product weekly
report tests passed 13/13. The model fixed the aliasing with `.copy()` but
broke the existing non-mapping fallback (`AttributeError: 'str' object has no
attribute 'copy'`); repairs repeated the same line. No capability, benchmark
or ASI/RSI claim follows.

## Protocol

- Base commit: `476ae6b3`; one detached worktree under `tmp/cava_gate_v23/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  `--replace-region`, shape/preserve guards, task-specific `--contract`, and
  fixed explicit-target selection / region import visibility / no-op guard.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  pinggy tunnel; preflight returned `OK`.
- Reference proof: hidden tests **2 failed, 2 passed** on the base;
  **4 passed** after `reference_patch.py`; region edit smoke test
  (`WeeklyReportArchive.record:stmt:5`) passed **4/4**;
  `tests/test_weekly_reports.py` **13 passed**.
- Wall time: **116.2 s**; model calls: 4 (plan + one edit + two repairs);
  one run only.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V23-T1 archive task_counts aliasing | fail | 4 | 105.4 s | fixed aliasing but broke non-mapping fallback; repairs unchanged |

The first edit applied:

```python
counts = review.get("task_counts", {}).copy()
```

Hidden tests after this edit: **3 passed, 1 failed**:

```
>       counts = review.get("task_counts", {}).copy()
E       AttributeError: 'str' object has no attribute 'copy'
FAILED ...::test_record_reuses_id_and_non_mapping_counts_fallback
```

Both repair rounds returned the same line and were rejected with
`edit produced no change`.

## Interpretation

- The explicit-target fix from v22 worked: only one region edit was attempted
  (no unrelated `_now` edits), and the region import/contract pipeline ran.
- The model correctly identified aliasing and fixed the main failure, but
  ignored the contract rule to preserve the non-mapping fallback.
- The remaining failure is a precision/regression issue in a one-statement
  repair, not truncation or harness mixing.

## Human-reviewed product fix

The clean reference behavior was applied to
`src/atomzero/weekly_reports.py`: `counts` is copied only when it is a dict,
otherwise falls back to `{}`. A regression test
`test_weekly_report_record_copies_task_counts` was added to
`tests/test_real_issue_regressions.py` covering both aliasing isolation and
the non-mapping fallback. Targeted tests passed **37/37**.

## Decision

- Record 0/1 as the v23 result; real-issue tally is now **7/18**.
- Do not reuse this task after changing the agent/model.
- Next (v24, new prereg): for one-line region repairs, include the exact
  regression assertion (`non-mapping fallback`) directly in the contract and
  add a repair rule against replacing a safe fallback with an unguarded
  `.copy()`/attribute call; use a fresh long-method issue with a purity test.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v23/results/summary.json`
- `data/cava_selfmaint_v23/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v23/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v23/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v23/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v23/run_gate.py`
