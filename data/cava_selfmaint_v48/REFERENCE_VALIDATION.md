# v48 reference validation

- Date: 2026-12-15
- Base: detached worktree of `3bf4dc53` (the v48 pre-registration commit)
- Drafting column: `gate_author --refine` on `ResearchQueue.add` reached
  `base-fail` on **round 0** (accepted in principle, human-edited for
  `tmp_path` isolation and proper topic strings).
- Hidden test: `data/cava_selfmaint_v48/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v48/reference_patch.py`
- Region target:
  `src/atomzero/research_queue.py:ResearchQueue.add:find:self._save()`

## 1. Drafting column verification

```
python research/gate_author.py --verify tmp/gate_author/v48
```

```json
{
  "gate": "v48",
  "problems": [],
  "base_commit": "573f1ec5",
  "base_passed": false,
  "reference_passed": true,
  "verdict": "ok"
}
```

## 2. Gate orchestrator deep validation (frozen package)

```
python research/gate_loop.py --gate cava_selfmaint_v48 --validate
```

Expected: `base_passed: false`, `reference_passed: true`, `verdict: ok`.

## 3. Product tests

`tests/test_research_queue.py` is expected to pass and is re-run with the
product fix.

No agent run was started for this validation.
