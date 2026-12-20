# calibrate.recommend_threshold accepts invalid target_precision and min_recall

In `src/atomzero/calibrate.py`, `recommend_threshold` never validates
`target_precision` or `min_recall` before comparing float precision/recall
against them. `None`, strings and lists crash with an opaque `TypeError`;
`NaN`/`inf` silently make `matched_target=False`; out-of-range values (`-0.1`,
`1.1`) silently alter the feasible set and can report `matched_target=True`.
`threshold_report` already enforces float conversion, finiteness and `0..1`
for its threshold, but these sibling parameters lack the same contract,
including through `calibrate_file`/CLI.

Validate/convert `target_precision` and `min_recall` (accepting numeric or
numeric strings, rejecting booleans, non-numeric, non-finite, and out-of-range
values with `ValueError`) while preserving valid recommendation behavior,
mapping validation, and length/empty-input errors.
