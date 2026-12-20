# context_budget.plan_hits coerces and clamps non-positive bounds

In `src/atomzero/context_budget.py`, `plan_hits` uses
`max(1, int(max_chars))` and `max(1, int(max_items))`. Bool, float, and numeric
string bounds are silently accepted/coerced and zero or negative bounds are
clamped to 1, mutating returned budget values instead of rejecting invalid
callers.

`plan_hits` must require positive integer `max_chars` and `max_items`
(rejecting bool, float, string, and non-positive values with `ValueError`)
while preserving valid budget selection, first-hit retention, dropped reasons,
and token estimates.
