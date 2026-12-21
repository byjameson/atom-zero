# ChatHuman.import_memory silently drops non-object entries

In `src/atomzero/chat_human.py`, `ChatHuman.import_memory` filters rows with
`if isinstance(row, dict)`, so corrupt non-object entries in `facts`,
`episodes` or `tasks` are silently dropped; the import is accepted, existing
memory is replaced and the file is overwritten.

`ChatHuman.import_memory` must reject non-object entries inside `facts`,
`episodes` or `tasks` with `ValueError` before replacing `self.data` or
writing the memory file, while preserving valid imports, list/size validation,
and existing memory on failure.
