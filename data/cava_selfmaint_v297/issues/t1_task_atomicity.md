# accepted_tools._compile coerces or leaks raw errors on invalid tool versions

In `src/atomzero/accepted_tools.py`, `accepted_tools._compile` uses bare `int(item.get("version", 1))`: `1.5`/`True` silently become 1, `"2"` becomes 2, while `None`, `"abc"` and `float("inf")` leak raw `TypeError`/`ValueError`/`OverflowError` through `load_tools` instead of `AcceptedToolError`.

`accepted_tools._compile` must validate `raw_version = item.get("version", 1)` is an int and not bool, otherwise raise `AcceptedToolError(f"{name}: version must be an integer")`, then store the validated integer, preserving valid versions, missing-default 1, bundled tools and existing validation.
