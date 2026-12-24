# chat_human._normalize_tags malformed container

In `src/atomzero/chat_human.py`, `_normalize_tags()` treats a dict as an iterable of keys (tagging keys as tags), turns bytes/bytearray into tag strings made of byte codes, and lets int/bool/other non-iterables leak TypeError instead of ValueError.

Dict, bytes/bytearray and non-iterable containers (int, bool, object) must raise ValueError with the tag-format message; None, strings, lists, tuples, sets and generators keep current normalization and validation behavior.
