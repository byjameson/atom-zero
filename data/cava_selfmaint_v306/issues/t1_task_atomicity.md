# skill_tools.parse_exact_skill leaks ValueError on huge numeric operands

In `src/atomzero/skill_tools.py`, `parse_exact_skill` converts matched digit groups with `int(value)` before the `try/except SkillToolError` block, so a 5000-digit operand raises `ValueError: Exceeds the limit (4300 digits) for integer string conversion` instead of returning `None`.

`parse_exact_skill` must move the `int()` conversions inside the try and catch `(SkillToolError, ValueError, OverflowError)`, returning None for huge/malformed tokens while preserving valid arithmetic/date controls, out-of-range results and empty input behavior.
