# relations._is_abbreviation_end misses single-letter initials

In `src/atomzero/relations.py`, relations._is_abbreviation_end returns False for single-letter initials like 'J.'/'A.'/'j.', so _sentences splits 'J. Smith went home.' and 'Dr. J. Smith went home.' after the initial.

_is_abbreviation_end must accept single-letter ASCII initials after known abbreviations as abbreviation ends, preserving 'Inc.', 'Dr.', 'U.S.', ordinary words and empty input behavior.
