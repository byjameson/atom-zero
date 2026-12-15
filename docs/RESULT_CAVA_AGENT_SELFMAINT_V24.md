# RESULT: Cava Agent self-maintenance gate v24 - 0/1

Status 2026-12-15: the pre-registered v24 real-issue gate observed **0/1**, the
**blocker** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V24.md`). The hidden tests
failed 1/4 on the base and passed 4/4 with the reference fix; product weekly
report tests passed 13/13. All three model replies were rejected by a
misconfigured preserve guard (`task_counts` is not a token in
`WeeklyReportArchive.list`), so the gate never evaluated the model's candidate
logic. No capability, benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `5fa4e051`; one detached worktree under `tmp/cava_gate_v24/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  `--replace-region`, shape/preserve guards, `--contract`,
  `--guard-attr copy`, and fixed explicit-target/region imports.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  pinggy tunnel; preflight returned `OK`.
- Reference proof: hidden tests **1 failed, 3 passed** on the base;
  **4 passed** after `reference_patch.py`; region edit smoke test
  (`WeeklyReportArchive.list:stmt:7`) passed **4/4**;
  `tests/test_weekly_reports.py` **13 passed**.
- Wall time: **201.7 s**; model calls: 4; one run only.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V24-T1 weekly list nested task_counts aliasing | fail | 4 | 191.3 s | all edits rejected by invalid preserve token `task_counts` |

The model produced a valid-looking region block (full `with self._lock:`
block) using a guarded shallow copy:

```python
item = {k: v.copy() if isinstance(v, dict) else v for k, v in entry.items()}
```

`--guard-attr copy` accepted it because the `.copy()` call is inside an
`isinstance(..., dict)` conditional. However every edit (initial and both
repairs) was rejected with:

```
ValueError: collateral change: preserved token missing: task_counts
```

`task_counts` is a data key in archive entries, not a token in the
`WeeklyReportArchive.list` source; requiring it made every region edit fail.
The worktree diff is empty.

## Harness fix after the gate

`apply_edit` now applies `--preserve` only to tokens that actually exist in the
old target function, so a stale/misconfigured preserve token cannot reject
every edit. A unit test covers this behavior; guard/region tests passed
**19/19**.

## Human-reviewed product fix

The clean reference behavior (`json.loads(json.dumps(entry))` for a deep
snapshot; JSON-safe entries and non-mapping values preserved) was applied to
`src/atomzero/weekly_reports.py` with the regression test
`test_weekly_report_list_copies_nested_task_counts` in
`tests/test_real_issue_regressions.py`. Targeted tests passed **41/41**.

## Decision

- Record 0/1 as the v24 result; real-issue tally is now **7/19**.
- Do not reuse this task after changing the agent/model.
- Next (v25, new prereg): verify preserve tokens against the target function
  source before freezing the runner, keep `--guard-attr copy` and the contract,
  and use a fresh unconsumed long-method issue with a purity test. Avoid
  reusing the v24 task.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v24/results/summary.json`
- `data/cava_selfmaint_v24/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v24/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v24/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v24/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v24/run_gate.py`
