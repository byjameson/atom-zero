# hungry.teacher_questions non-finite count overflow

In `src/atomzero/hungry.py`, int(count) raises OverflowError outside except (TypeError, ValueError), escaping before fallback count=3 is reached.

Add `OverflowError` to the count conversion `except` tuple.
