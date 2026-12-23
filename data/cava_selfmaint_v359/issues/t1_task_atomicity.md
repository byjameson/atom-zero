# skills._validate_skill coerces or overflows max_chunks

In `src/atomzero/skills.py`, _validate_skill accepts bool/float/string or oversized max_chunks values, coercing or leaking OverflowError instead of SkillError.

Require max_chunks to be a real JSON integer (bool excluded) clamped to 1..12; raise SkillError for invalid values without OverflowError, preserving valid clamped behavior.
