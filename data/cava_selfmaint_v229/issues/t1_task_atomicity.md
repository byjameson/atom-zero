# priority.score_task compares due dates in non-UTC local timezone

In `src/atomzero/priority.py`, `score_task` attaches UTC only to naive
datetimes and leaves aware non-UTC `now` unconverted before `_due_bonus`
compares `due.date()` with `now.date()`, so the same UTC instant gets
different due/overdue scores and reasons depending on timezone offset.

`score_task` must normalize any aware `now` to UTC before due-date comparisons
so the same instant produces identical score/reasons regardless of timezone
offset, while preserving naive-as-UTC behavior, UTC scoring, priority/state/
age rules, and `rank_tasks` determinism.
