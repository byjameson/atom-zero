# v33 reference validation

- Date: 2026-12-15
- Base: detached worktree of `e7434f80` (the v33 pre-registration commit)
- Patch: `data/cava_selfmaint_v33/reference_patch.py` (two regions)
- Hidden test: `data/cava_selfmaint_v33/hidden/test_t1.py`, copied to
  `tests/test_cava_v33_t1.py`
- Region targets:
  - `src/atomzero/tool_registry.py:ToolRegistry.list:find:return [{key: value`
  - `src/atomzero/tool_registry.py:ToolRegistry.get:find:return item`
- Preserve pre-check: `path` and `self.tools` in `list`, `return None` in
  `get` (all verified in the old method sources).

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v33_t1.py -q
```

Result: **2 failed, 2 passed**: mutating the `list()` entry's `triggers`
changed `registry.tools[0]`, and `get("demo")` returned the internal entry
identity. Shape/field and save/round-trip tests passed.

## 2. Reference fix

```
python data/cava_selfmaint_v33/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v33_t1.py -q
```

Result: **4 passed** in 0.54 s.

## 3. Two-region find selector smoke test

Applying the deep-copy replacement to `list` with
`apply_edit(..., selector="find:return [{key: value")` succeeded; the second
selector `find:return item` still matched the current source afterwards, and
applying the second replacement produced **4 passed** in 0.35 s.

## 4. Existing product tests with the fix

```
python -m pytest tests/test_tool_registry.py -q
```

Result: **3 passed** in 0.40 s.

No agent run was started for this validation.
