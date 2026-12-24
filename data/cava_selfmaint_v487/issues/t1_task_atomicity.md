# version_diff.diff_blocks input type validation

In `src/atomzero/version_diff.py`, `diff_blocks()` passes inputs to SequenceMatcher without validation: non-sequences leak TypeError, strings are char-diffed silently, and non-string items (incl. unhashable dicts) produce corrupt entries or TypeError.

Non-list/non-sequence inputs and lists/tuples containing non-strings must raise ValueError; valid list/tuple string blocks keep the same added/removed/changed/unchanged/similarity output.
