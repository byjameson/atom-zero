# An idiom is scored as a refusal

`score_candidate` in `src/atomzero/rerank.py` marks a candidate as a refusal
whenever `REFUSAL` matches, and the pattern starts with a bare `i can't`. The
common idiom "I can't believe ..." therefore demotes a candidate that actually
contains the answer: for `"I can't believe the launch code is L-7781!"` the
`useful` and `clean` fields drop to zero and a content-free note is chosen
instead.

Replace the selected refusal computation so an "I can't believe/wait/stop/even"
idiom is not treated as a refusal while a real refusal
("I can't help with that.") still is. The marker check must stay.
