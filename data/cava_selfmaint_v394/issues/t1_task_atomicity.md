# relations.extract_relations Turkish-aware dedup and sort

In `src/atomzero/relations.py`, dedup and sort use `str.casefold()`, which turns `"İstanbul"` into `"i"` + combining dot, not `"istanbul"`. The same relation in both spellings is returned twice (`count=2`) and sorting `IŞYdır` vs `İstanbul` uses the wrong order (`IŞYdır` first instead of `İstanbul` first).

Replace `.casefold()` with `_fold(...)` for subject/object in the dedup key and sort key.
