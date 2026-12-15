# V36-T1 --replace-region silently falls back to whole-method replacement

Repair the `elif action == "replace_region":` branch inside `apply_edit` in
`research/cava_function_agent.py` with one region edit
(`find:except ValueError as exc:`).

## Current defect

When `replace_region` raises a "full function" error, the branch calls
`add_method` or `replace_function`, so a region target can replace a whole
method. The resulting error message then points at shape/preserve checks and
hides the real cause.

## Required behavior

- A full class or full method block on a `--replace-region` target raises a
  `ValueError` whose message mentions the region/statement shape.
- The target file is not modified when the block is a full class/method.
- A legitimate statement block still replaces only the selected region.
- No other `apply_edit` behavior changes.
- Replace only the `try/except` fallback in the region branch with a direct
  `replace_region(...)` call.

Run `python -m pytest tests/test_cava_v36_t1.py -q`.
