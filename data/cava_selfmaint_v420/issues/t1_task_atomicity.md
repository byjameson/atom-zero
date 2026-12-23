# chat_human.retrieve non-positive k

In `src/atomzero/chat_human.py`, `ChatHuman.retrieve()` appends the first unique match before checking `len(out) >= k`, so `k=0` or negative `k` still returns one matching memory item instead of an empty list.

Non-positive `k` must return `[]`; positive/default `k` ordering, duplicate suppression, closed-task exclusion and memory data stay unchanged.
