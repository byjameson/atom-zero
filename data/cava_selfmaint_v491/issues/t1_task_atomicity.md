# conversation_memory._tokens Turkish dotted I + non-string

In `src/atomzero/conversation_memory.py`, `_tokens()` uses plain `.lower()`, so capital dotted `İ` leaves a combining dot and `"İstanbul"` tokenizes as `["i", "stanbul"]`; truthy non-string input has no `.lower()` and raises AttributeError.

`_tokens()` must fold Turkish dotted `İ` and ASCII `I` to `i` without splitting words (including combining `i`+U+0307 sequences), stringify truthy non-string input safely, return `[]` for falsy input, and keep ASCII/punctuation/digit/underscore tokenization, `_key`, `_stems`, and key limits unchanged.
