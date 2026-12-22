# ResearchQueue.stats status='total' overwrites aggregate total

In `src/atomzero/research_queue.py`, A queue with items status `["total", "pending", "pending"]` returns `{'total': 1, 'pending': 2}` while `len(queue.list()) == 3`; status count expansion overwrites reserved `total`.

`ResearchQueue.stats` must keep aggregate `total` equal to `len(items)` even when status count expansion contains `total`, preserving other status counts.
