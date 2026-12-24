# curiosity.curiosity_items non-finite/invalid limit

In `src/atomzero/curiosity.py`, `curiosity_items()` calls `int(limit)` unguarded; inf/-inf raise OverflowError, nan raises plain ValueError and bad types raise TypeError instead of the module's CuriosityError contract.

Invalid/non-finite limit must raise CuriosityError (never OverflowError/plain ValueError/TypeError); valid int, integral float, numeric string, zero/negative limits, filtering and queue=None behavior stay unchanged.
