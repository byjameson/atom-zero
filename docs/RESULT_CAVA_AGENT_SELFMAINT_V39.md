# RESULT: Cava Agent self-maintenance gate v39 - 1/1

Status 2026-12-15: the pre-registered v39 real-issue gate observed **1/1**, the
**real fix passes** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V39.md`). The 14B
agent repaired `WeeklyReportArchive.keep_preview` in one edit on the first
model call: the returned preview entries are now independent copies. The hidden
tests failed 1/3 on the base and passed 3/3 with the reference fix; the
weekly-reports suite passed. No capability, benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `0d11c279`; one detached worktree under `tmp/cava_gate_v39/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  one `--replace-region` target, `find:` selector, strict region semantics,
  hardened parser, the new bounded extra repair round, checkpoints, 600 s
  budget, preserve/guard checks and the contract.
- Preserve pre-check: `removed` and `_keep_split` in the old method source.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  Cloudflare quick tunnel; preflight returned `OK`.
- Reference proof: hidden tests **1 failed, 2 passed** on the base;
  **3 passed** after `reference_patch.py`; find-region smoke test passed
  **3/3**; product weekly-report tests passed (13 at v34; unchanged here).
- Wall time: **61.3 s**; model calls: 2 (plan + 1 edit); no repair round was
  needed, so the new extra-round budget was not exercised by this run.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V39-T1 keep_preview nested task_counts | pass | 2 | 50.7 s | none |

The model's edit was:

```python
return [copy.deepcopy(item) for item in removed]
```

It kept `_keep_split`, the removed-entry semantics and every field. The
human-reviewed product fix kept the same `copy.deepcopy` form for consistency
with the v34 `record`/`get` fix.

## Harness note (same day, human-reviewed)

Before this gate, the repair loop was extended so that a repair round which
**applies** an edit but leaves tests red gets one bounded extra round
(`docs/HARNESS_REPAIR_LOOP_2026-12-15.md`, `tests/test_repair_loop.py`). v39
did not need it (first edit passed), so it remains exercised only by the
fake-model test for now.

## Human-reviewed product fix

- `src/atomzero/weekly_reports.py`: `keep_preview` returns
  `[copy.deepcopy(item) for item in removed]`.
- Regression test `test_weekly_report_keep_preview_copies_task_counts` added to
  `tests/test_real_issue_regressions.py`.
- Targeted tests: **47 passed** (regressions + weekly reports + repair loop).

## Decision

- Record 1/1 as the v39 result; real-issue tally is now **15/31**.
- Do not reuse this task after changing the agent/model.
- Next (v40, new prereg): pick a different module/class of issue; the alias
  finder is nearly exhausted, so the next scan should target list-return
  helpers or state-snapshot APIs rather than shallow `dict()` copies.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v39/results/summary.json`
- `data/cava_selfmaint_v39/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v39/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v39/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v39/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v39/run_gate.py`
