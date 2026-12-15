# v21 reference validation

- Date: 2026-12-15
- Base: detached worktree of `f1462c39` (the v21 pre-registration commit)
- Patch: `data/cava_selfmaint_v21/reference_patch.py`
- Hidden test: `data/cava_selfmaint_v21/hidden/test_t1.py`, copied to
  `tests/test_cava_v21_t1.py`
- Region target: `src/atomzero/briefing.py:build_briefing:stmt:31`

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v21_t1.py -q
```

Result: **2 failed, 2 passed**:

- `generated` was a `datetime` object instead of `"2026-11-22 09:00"`;
- the title line contained `09:00:00` instead of `09:00`;
- string/`None` `now` behavior and due/overdue counts passed;
- purity/idempotence passed.

## 2. Reference fix

```
python data/cava_selfmaint_v21/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v21_t1.py -q
```

Result: **4 passed** in 0.73 s.

## 3. Region edit smoke test

`region_source(..., "build_briefing", "stmt:31")` returned
`stamp = (now or time.strftime("%Y-%m-%d %H:%M"))`; applying the fenced
replacement with `apply_edit(..., "replace_region", ..., selector="stmt:31")`
produced **4 passed** in 0.87 s.

## 4. Existing product tests with the fix

```
python -m pytest tests/test_briefing.py -q
```

Result: **31 passed** in 3.30 s.

No agent run was started for this validation.
