# skill_tools.date_offset boundary OverflowError

In `src/atomzero/skill_tools.py`, `date_offset()` adds the clamped day offset to `base` without guarding Python date-range overflow; dates near year 1/9999 raise raw OverflowError instead of SkillToolError and parse_exact_skill leaks it.

date_offset must raise SkillToolError (never raw OverflowError) when base + timedelta(days=...) leaves Python's representable date range (max/min boundaries and huge day counts); parse_exact_skill returns None for such a prompt; valid boundary/regular offsets and other SkillToolError behavior stay unchanged.
