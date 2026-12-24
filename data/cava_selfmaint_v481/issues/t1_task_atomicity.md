# doc_memory.embed_text invalid dim validation

In `src/atomzero/doc_memory.py`, `embed_text()` never validates `dim`: dim=0 raises ZeroDivisionError, negative raises IndexError, bools silently return short vectors, and non-int values leak TypeError.

Invalid dim (0, negative, bool, float, str, None, other non-int) must raise ValueError and never return a vector or leak another exception; default dim 512, dim=8/1, falsy text coercion and embedding_similarity stay unchanged.
