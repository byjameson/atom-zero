# research_queue.ResearchQueue.run_approved infinite limit overflow

In `src/atomzero/research_queue.py`, int(float('inf')) raises raw OverflowError outside except (TypeError, ValueError), escaping the documented ResearchQueueError('limit must be an integer').

Add `OverflowError` to the limit conversion `except` tuple.
