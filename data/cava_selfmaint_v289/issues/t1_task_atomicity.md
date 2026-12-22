# escalation._unit_number leaks OverflowError on huge Python ints

In `src/atomzero/escalation.py`, `_unit_number` guards bool/non-numeric inputs and checks `math.isfinite`, but calls `float(value)` directly; a huge JSON-derived Python int (e.g. `10**400` or `-(10**400)`) raises `OverflowError` instead of the documented `ValueError` for a value outside `[0, 1]`, leaking through `decide` task confidence/policy `min_local_confidence` and the CLI.

`_unit_number` must catch `OverflowError` from `float(value)` and raise the existing `ValueError(f"{name} must be a number between 0 and 1")`, preserving all other validation, routing and CLI behavior.
