# add_teacher_note silently coerces non-string metadata

In `src/atomzero/teacher_notes.py`, `add_teacher_note` wraps `teacher`,
`model`, `topic`, and `source_url` with `str(... or ...)`. Truthy non-string
values are silently coerced (`teacher=123 -> "123"`, `teacher=True -> "True"`,
`topic=["t"] -> "['t']"`, `source_url=[] -> ""`, `model=False -> ""`) instead
of rejected like non-string answers.

`add_teacher_note` must reject non-string `teacher`, `model`, `topic`, and
`source_url` values with `ValueError` (preserving `None`/empty-string
defaults), while preserving valid string metadata, provenance, answer
type/bytes handling, limits, control-character checks, and URL validation.
