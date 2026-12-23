# research_queue._next_id oversized stored ids

In `src/atomzero/research_queue.py`, `ResearchQueue._next_id()` converts stored `r<N>` ids with `int()` without protection. A persisted queue entry whose id is `r` plus more than Python's 4300-digit integer-string limit makes `int()` raise ValueError, so `add()` cannot allocate a new id and crashes.

`ResearchQueue._next_id()` must ignore numeric ids whose digits overflow/are unusable just like other non-matching ids, so `add()` allocates the next id from valid `r<N>` entries; valid ids keep the existing 4-digit formatting behavior.
