# FeedbackStore.add accepts non-integer ratings via int coercion

In `src/atomzero/feedback.py`, `FeedbackStore.add` converts the rating with
`rating = int(rating)`, silently accepting booleans, floats, and numeric
strings (`True -> 1`, `False -> 0`, `0.9 -> 0`, `1.9 -> 1`, `-1.5 -> -1`,
`"1" -> 1`) instead of requiring an actual integer in `-1/0/1`.

`FeedbackStore.add` must reject non-integer ratings (bool, float, numeric
string, etc.) with `FeedbackError` without creating an item, while preserving
valid `-1/0/1` ratings, duplicate detection, and approval rules.
