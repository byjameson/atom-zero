# RESULT: Cava Agent self-maintenance gate v46 - 1/1

Status 2026-12-15: the pre-registered v46 **error-path** gate observed **1/1**,
the "real fix passes" band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V46.md`). This is
a new defect class after the aliasing/ownership series: `record` now rolls the
archive back to disk when saving fails. The run was launched through
`research/gate_loop.py --run`. The hidden tests failed 1/3 on the base and
passed 3/3 with the reference fix; the weekly-reports suite passed 13/13. No
capability, benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `a9d932ca`; one detached worktree under `tmp/cava_gate_v46/`.
- Orchestrator: `gate_loop.py --validate` returned
  `{"base_passed": false, "reference_passed": true, "verdict": "ok"}`; the run
  used `--run`.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  **Pinggy** tunnel; preflight returned `OK`.
- Reference proof: hidden tests **1 failed, 2 passed** on the base;
  **3 passed** after the reference; `tests/test_weekly_reports.py` **13
  passed**.
- Wall time: **61.3 s** (task 51.2 s); model calls: 2 (plan + 1 edit); no
  repair needed.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V46-T1 record save-failure rollback | pass | 2 | 51.2 s | none |

The model's edit:

```python
try:
    self._save()
except Exception as e:
    self.reports = self._load()
    raise e
```

Behaviorally correct (reload + re-raise). The human-reviewed fix uses
`self._reload()` and a bare `raise` to keep the original traceback.

## Human-reviewed product fix

- `src/atomzero/weekly_reports.py`: the `_save()` call in `record` is wrapped;
  on failure the archive reloads from disk and re-raises.
- Regression test `test_weekly_report_record_rolls_back_on_save_failure` added
  to `tests/test_real_issue_regressions.py`.
- Targeted tests: **55 passed** (weekly reports + regressions + gate author).

## Decision

- Record 1/1 as the v46 result; real-issue tally is now **19/33**.
- Do not reuse this task after changing the agent/model.
- Same turn: the prereg/hidden-test drafting column
  (`research/gate_author.py`) was added with independent base-fail/
  reference-pass verification; see `docs/GATE_AUTHOR_2026-12-15.md`.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v46/results/summary.json`
- `data/cava_selfmaint_v46/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v46/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v46/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v46/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v46/run_gate.py`
