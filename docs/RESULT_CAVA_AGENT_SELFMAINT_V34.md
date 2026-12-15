# RESULT: Cava Agent self-maintenance gate v34 - 1/1

Status 2026-12-15: the pre-registered v34 real-issue gate observed **1/1**, the
**real fix passes** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V34.md`). This is
the second consecutive **two-region** pass and the first gate with **no repair
round**: plan + two edits, 3 model calls. Both `WeeklyReportArchive.record` and
`WeeklyReportArchive.get` now return independent entries. The hidden tests
failed 2/4 on the base and passed 4/4 with the reference fix; product
weekly-report tests passed 13/13. No capability, benchmark or ASI/RSI claim
follows.

## Protocol

- Base commit: `c5683dd0`; one detached worktree under `tmp/cava_gate_v34/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  two `--replace-region` targets, `find:` selectors, hardened last-two-fences
  block parser, incremental checkpoints, 600 s budget, preserve/guard checks
  and the two-region contract.
- Preserve pre-check before freeze: `task_counts` and `self.reports` in
  `record`; `report_id` in `get`.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  Cloudflare quick tunnel; preflight returned `OK`.
- Reference proof: hidden tests **2 failed, 2 passed** on the base;
  **4 passed** after `reference_patch.py`; two-region find-selector smoke test
  passed **4/4**; `tests/test_weekly_reports.py` **13 passed**.
- Wall time: **92.7 s**; model calls: 3 (plan + 2 edits); no repair calls; final
  trace written.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V34-T1 WeeklyReportArchive shallow returns (two regions) | pass | 3 | 82.7 s | none |

The model's edits deep-copied both returns:

```python
# record (after self._save())
return copy.deepcopy(entry)
# get (inside the id match)
return copy.deepcopy(entry)
```

The model imported `copy` locally inside both methods. The human-reviewed
product fix moved the import to module level and kept the same behavior.

## Interpretation

- The v33 finding transferred: after the contract said "deep-copy the returned
  entry", the model applied it to both regions without over-narrowing fields.
- No double-fence or prose-prefixed output this run; the hardened parser was
  not exercised. The previous gate's repair cost (2 calls) is gone here, but
  one clean run is not a trend.
- First edit still left the suite red (region 2 pending), which is expected for
  a two-region task; the second edit turned it green.

## Human-reviewed product fix

`src/atomzero/weekly_reports.py`:

- module-level `import copy`;
- `record` returns `copy.deepcopy(entry)`;
- `get` returns `copy.deepcopy(entry)`; the not-found error is unchanged.

Regression test `test_weekly_report_record_and_get_copy_task_counts` added to
`tests/test_real_issue_regressions.py`. Targeted tests: **47 passed**
(weekly reports + regressions + issue finder).

Also added this turn: `research/issue_finder.py` (deterministic AST candidate
finder, 6 tests) which surfaced the next candidates, including
`skills.ChainRecipeRegistry.list/get` and `skills.SkillRegistry.list`.

## Decision

- Record 1/1 as the v34 result; real-issue tally is now **13/29**.
- Do not reuse this task after changing the agent/model.
- Next (v35, new prereg): `skills.ChainRecipeRegistry.list` + `get`
  (list-typed `steps` by reference and direct internal recipe return) — a
  different module, same two-region shape.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v34/results/summary.json`
- `data/cava_selfmaint_v34/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v34/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v34/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v34/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v34/run_gate.py`
