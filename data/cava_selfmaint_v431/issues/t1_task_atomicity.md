# briefing.plan_goal non-finite max_steps

In `src/atomzero/briefing.py`, `plan_goal()` converts `int(max_steps)` inside except (TypeError, ValueError); inf/-inf raise OverflowError instead of falling back to 3 steps like nan/bad strings.

Non-finite `max_steps` (±inf) must fall back to 3 like nan/invalid strings; valid/clamped values, goal validation and plan output stay unchanged.
