# v6 reference validation

- Date: 2026-12-14
- Base: detached worktree of `13184507` (the v6 pre-registration commit)
- Patch: `data/cava_selfmaint_v6/reference_patch.py`
- Hidden tests: `data/cava_selfmaint_v6/hidden/test_t1.py` .. `test_t6.py`,
  copied to `tests/test_cava_v6_t1.py` .. `tests/test_cava_v6_t6.py`
- Command:

```
python -m pytest tests/test_cava_v6_t1.py tests/test_cava_v6_t2.py \
  tests/test_cava_v6_t3.py tests/test_cava_v6_t4.py \
  tests/test_cava_v6_t5.py tests/test_cava_v6_t6.py -q
```

Result: **14 passed** in 2.07 s. No agent run was started.
