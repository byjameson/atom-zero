# instruction_verifier.select_answer default unknown patterns

In `src/atomzero/instruction_verifier.py`, `select_answer()` passes `patterns=None` when `unknown_patterns` is None, disabling default `UNKNOWN_PATTERNS` in unknown prompts, and substitutes UNKNOWN_MARKERS when an explicit empty `unknown_markers` tuple is passed.

`select_answer()` must forward `UNKNOWN_PATTERNS` by default and preserve explicit empty tuples/lists so markers/patterns can be disabled; explicit patterns/markers and non-unknown rules stay unchanged.
