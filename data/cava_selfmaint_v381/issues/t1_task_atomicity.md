# curiosity.propose_from_gaps non-finite integer args overflow

In `src/atomzero/curiosity.py`, int(min_count)/int(pages) raise OverflowError outside except (TypeError, ValueError) as exc, bypassing the CuriosityError conversion guard.

Add `OverflowError` to the conversion `except` tuple that raises `CuriosityError`.
