# doc_memory.DocMemory.import_jsonl falsy source coercion

In `src/atomzero/doc_memory.py`, `DocMemory.import_jsonl()` uses `record.get("source", "")`; explicit None/False/0 sources are stringified into 'None'/'False'/'0' and imported as bogus provenance instead of failing the line with 'source is required'.

Falsy source metadata must be rejected as a failed line with 'source is required'; valid/truthy sources, trimming, case, export/import roundtrip, malformed records and blank-line handling stay unchanged.
