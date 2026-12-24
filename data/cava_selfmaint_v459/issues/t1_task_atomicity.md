# doc_memory._char_ngrams None/falsy text coercion

In `src/atomzero/doc_memory.py`, `_char_ngrams()` uses `str(text).lower()` without the `or ""` fallback used by sibling text helpers; None/0/False become literal 'none'/'0'/'false' and produce non-zero embeddings, so embed_text(None) differs from embed_text('') and similarity(None, None) is 1.0 instead of 0.0.

None/falsy text must fold to empty ngrams/zero vector/zero similarity; valid strings, case folding, truthy non-string coercion, whitespace/punctuation-only text and custom dims stay unchanged.
