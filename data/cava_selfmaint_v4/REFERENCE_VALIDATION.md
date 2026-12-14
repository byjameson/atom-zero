# v4 reference validation

- Date: 2026-12-14
- Base: detached worktree of `f5e4149a` (the v4 pre-registration commit)
- Patch: `data/cava_selfmaint_v4/reference_patch.py`
- Hidden tests: `data/cava_selfmaint_v4/hidden/test_t1.py` .. `test_t6.py`,
  copied to `tests/test_cava_v4_t1.py` .. `tests/test_cava_v4_t6.py`
- Command:

```
python -m pytest tests/test_cava_v4_t1.py tests/test_cava_v4_t2.py \
  tests/test_cava_v4_t3.py tests/test_cava_v4_t4.py \
  tests/test_cava_v4_t5.py tests/test_cava_v4_t6.py -q
```

Result: **16 passed** in 2.55 s. No agent run was started.
