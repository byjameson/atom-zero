# chat_human._tokens Turkish dotted I fold

In `src/atomzero/chat_human.py`, `_tokens()` uses `text.lower()` with ASCII regex [a-z0-9]+, so Turkish dotted I (U+0130) tokenizes as 'zmir'/'stanbul' and ChatHuman.retrieve misses facts when queried with the other spelling; non-str text also raises AttributeError.

Dotted-I/combining-dot text must fold to ASCII 'i' tokens, non-str text must be normalized (None/0 -> empty, truthy -> str), and ascii/empty/len/punctuation/retrieve controls stay unchanged.
