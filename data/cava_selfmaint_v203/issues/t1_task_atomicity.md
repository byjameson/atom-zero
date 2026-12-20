# improvement._render_plan overflows and loses precision on integer priorities

In `src/atomzero/improvement.py`, `_render_plan` renders action `priority`
with `f"{action['priority']:g}"`. For Python ints, `:g` converts to float:
`10**400` raises uncaught `OverflowError: int too large to convert to float`
and `2**53 + 1` renders as `9.0072e+15`, losing exact precision. `build_plan`
explicitly preserves exact integer priorities (existing
`test_build_plan_keeps_large_integer_priorities`), and JSON output preserves
them, so human rendering is inconsistent and crashes.

Render integer action priorities exactly with `str()` without float
conversion/overflow (including `10**400`, `-(10**400)`, and `2**53 + 1`)
while preserving float `:g` formatting, headers, acceptance/approval lines,
and normal/empty plans.
