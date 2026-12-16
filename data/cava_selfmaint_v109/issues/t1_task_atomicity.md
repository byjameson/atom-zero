# strip_query_stopwords misses uppercase Turkish stopwords

`strip_query_stopwords` in `src/atomzero/morphology.py` filters an already
tokenized query with `word.lower() not in TURKISH_STOPWORDS`. Python's
`str.lower()` maps capital dotted `İ` to `i` followed by a combining dot
(`i\u0307`), so uppercase Turkish stopwords such as `İÇİN`, `GİBİ`, `DEĞİL`,
`ÇOK`, `ÖNCE`, `ŞEY` and `VE` do not match the lowercase stopword set and
survive filtering. Lowercase `için` is dropped correctly, so the result
depends only on the input casing.

The module already provides `turkish_lower`, which replaces `İ` and `I` with
`i` before lowercasing and is used by the other normalization helpers.

Replace the selected return statement (base lines 132-133, selector needle
`word.lower() not in TURKISH_STOPWORDS`) so the membership check uses
`turkish_lower(word)` while returning the original tokens and still filtering
against `TURKISH_STOPWORDS`. Lowercase behavior and content-word preservation
must stay unchanged.
