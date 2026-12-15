# v49 reference validation

- Date: 2026-12-15
- Base: detached worktree of `b39e0e03` (the v49 pre-registration commit)
- Drafting column: `gate_author --refine` on `WeeklyReportArchive.delete`
  reached `base-fail` on **round 0** with the tightened prompt. The draft was
  accepted and human-strengthened (full-list comparison, success/not-found
  tests).
- Hidden test: `data/cava_selfmaint_v49/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v49/reference_patch.py`
- Region target:
  `src/atomzero/weekly_reports.py:WeeklyReportArchive.delete:find:self._save()`

## 1. Drafting column verification

```
python research/gate_author.py --verify tmp/gate_author/cava_selfmaint_v49
```

```json
{
  "gate": "cava_selfmaint_v49",
  "problems": [],
  "base_commit": "d0b4c906",
  "base_passed": false,
  "reference_passed": true,
  "verdict": "ok"
}
```

## 2. Gate orchestrator deep validation (frozen package)

```
python research/gate_loop.py --gate cava_selfmaint_v49 --validate
```

Expected: `base_passed: false`, `reference_passed: true`, `verdict: ok`.

## 3. Product tests

`tests/test_weekly_reports.py` is re-run with the product fix.
