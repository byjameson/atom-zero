# knowledge_gaps._next_id oversized stored gap ids

In `src/atomzero/knowledge_gaps.py`, `KnowledgeGapStore._next_id()` converts stored `g<N>` ids with `int()` without protection. A persisted gap whose id is `g` plus more than Python's 4300-digit integer-string limit makes `int()` raise `ValueError`, so `add()` cannot allocate a new id and crashes.

`KnowledgeGapStore._next_id()` must ignore numeric ids whose digits overflow/are unusable just like other non-matching ids, so `add()` allocates the next id from valid `g<N>` entries; valid ids keep the existing 4-digit formatting behavior.
