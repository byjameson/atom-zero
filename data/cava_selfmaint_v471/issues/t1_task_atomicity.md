# claims._normalized Turkish dotted I fold

In `src/atomzero/claims.py`, `_normalized()` uses `.lower()` only; Turkish capital dotted I (U+0130) becomes 'i' plus combining dot U+0307, so dotted-I and ASCII-i claims normalize differently and receive different claim IDs.

Dotted-I text (and combining dot U+0307) must fold to ASCII 'i' so dotted/ASCII claim IDs match; whitespace, None/empty, other diacritics, punctuation, digits and ASCII IDs stay unchanged.
