# v5 reference validation

- Date: 2026-12-14
- Base: detached worktree of `d1d61f60` (the v5 pre-registration commit)
- Patch: `data/cava_selfmaint_v5/reference_patch.py`
- Hidden tests: `data/cava_selfmaint_v5/hidden/test_t1.py` .. `test_t6.py`,
  copied to `tests/test_cava_v5_t1.py` .. `tests/test_cava_v5_t6.py`
- Command:

```
python -m pytest tests/test_cava_v5_t1.py tests/test_cava_v5_t2.py \
  tests/test_cava_v5_t3.py tests/test_cava_v5_t4.py \
  tests/test_cava_v5_t5.py tests/test_cava_v5_t6.py -q
```

Result: **13 passed** in 2.33 s. No agent run was started.
