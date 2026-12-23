# priority._tags oversized-int tag JSON ValueError

In `src/atomzero/priority.py`, `_tags()` parses a string `tags` field with `json.loads` inside `except json.JSONDecodeError`. A JSON integer literal over Python's 4300-digit limit makes `json.loads` raise a plain ValueError, escaping `_tags()`, `score_task()` and `rank_tasks()` instead of treating malformed tag JSON as empty.

Malformed JSON tag text whose parse raises a plain ValueError (e.g. integer over the digit limit) must fall back to an empty tag set like JSONDecodeError; valid JSON tag strings and collection tags stay unchanged.
