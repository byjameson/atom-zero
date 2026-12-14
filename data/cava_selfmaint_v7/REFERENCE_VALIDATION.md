# v7 reference validation

- Date: 2026-12-14
- Base: detached worktree of `e8dcf2dc` (the v7 pre-registration commit)
- Patch: `data/cava_selfmaint_v7/reference_patch.py`
- Hidden tests: `data/cava_selfmaint_v7/hidden/test_t1.py` .. `test_t6.py`,
  copied to `tests/test_cava_v7_t1.py` .. `tests/test_cava_v7_t6.py`
- Command:

```
python -m pytest tests/test_cava_v7_t1.py tests/test_cava_v7_t2.py \
  tests/test_cava_v7_t3.py tests/test_cava_v7_t4.py \
  tests/test_cava_v7_t5.py tests/test_cava_v7_t6.py -q
```

Result: **12 passed** in 2.22 s. No agent run was started.
