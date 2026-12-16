# date_offset raises OverflowError for huge day/week offsets

`date_offset` in `src/atomzero/skill_tools.py` accepts integer `days`/`weeks`
values without any magnitude bound and computes
`result = base + timedelta(days=days + 7 * weeks)`. For huge values such as
`days=10**18` or `weeks=10**18` (positive or negative), constructing
`timedelta` or adding it to the date raises `OverflowError` before the existing
`MIN_DATE..MAX_DATE` range check can run and raise `SkillToolError("date out of
range")`. `parse_exact_skill` catches only `(SkillToolError, ValueError)`, so a
frozen date prompt containing an enormous digit count, such as
`Starting from 2024-01-01, advance 999999999999999999 days...`, also raises
`OverflowError` instead of returning `None` as the module contract requires for
out-of-range prompts.

Replace the selected arithmetic assignment (base line 81, selector needle
`result = base + timedelta(days=days + 7 * weeks)`) so the computed day delta is
clamped to a magnitude larger than the full supported 1900-2100 date span
before `timedelta` is constructed (for example `max(-100000, min(100000, days
+ 7 * weeks))`). Because 100000 days exceeds the entire supported span
(approximately 73,414 days), any clamped huge offset still lands outside
`MIN_DATE..MAX_DATE` and is rejected by the existing `SkillToolError("date out
of range")` statement; valid in-range offsets return the same dates as before.
Preserve the integer type checks, ISO-date parsing error handling, range check
and ISO output format. The selected region is only the arithmetic assignment.
