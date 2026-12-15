# v50 reference validation

- Date: 2026-12-15
- Base: detached worktree of `e9df52a4` (the v50 pre-registration commit)
- Drafting column: `gate_author --refine` on `WeeklyReportArchive.keep`
  reached `base-fail` on **round 0**; the draft was accepted and a success test
  was added by the human review.
- Hidden test: `data/cava_selfmaint_v50/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v50/reference_patch.py`
- Region target:
  `src/atomzero/weekly_reports.py:WeeklyReportArchive.keep:find:self._save()`

## 1. Drafting column verification

```json
{
  "gate": "cava_selfmaint_v50",
  "problems": [],
  "base_commit": "9e090807",
  "base_passed": false,
  "reference_passed": true,
  "verdict": "ok"
}
```

## 2. Gate orchestrator deep validation (frozen package)

Expected: `base_passed: false`, `reference_passed: true`, `verdict: ok`.

## 3. Product tests

`tests/test_weekly_reports.py` is re-run with the product fix.

## 4. Unattended runner

This gate is the first package executed through
`research/unattended_loop.py` (threshold 0.8, max two consecutive failures);
the session summary is written to `results/unattended.json`.
