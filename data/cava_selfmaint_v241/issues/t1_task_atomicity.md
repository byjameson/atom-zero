# doctor.check_docs_index mutates existing document index files

In `src/atomzero/doctor.py`, `check_docs_index` opens any existing path via
`DocMemory(path)`, which creates schemas/migrations. A zero-byte file becomes
a 45,056-byte valid index reported `ok`, and an unrelated SQLite database
gains all Atom Zero tables and columns.

`doctor.check_docs_index` must validate an existing document index without
creating tables or modifying file bytes, returning `fail` for empty,
unrelated-SQLite or partial-schema files while preserving `ok`/`fail` behavior
for valid indexes.
