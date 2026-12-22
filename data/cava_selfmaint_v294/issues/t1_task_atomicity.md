# teacher_verification._min_support leaks OverflowError on huge Python ints

In `src/atomzero/teacher_verification.py`, `_min_support` guards bool/non-numeric inputs and checks `math.isfinite`, but calls `float(value)` directly; a huge JSON-derived Python int such as `10**400` or `-(10**400)` raises `OverflowError` instead of the documented `ValueError` for a value outside [0, 1], leaking through `verify_answer(..., min_support=...)`.

`_min_support` must catch `OverflowError` from `float(value)` and raise the existing `ValueError("min_support must be a number between 0 and 1")`, preserving all other validation, valid endpoints, verification behavior and empty results.
