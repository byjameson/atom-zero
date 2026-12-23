# doc_memory.sync_directory '.' empty default prefix

In `src/atomzero/doc_memory.py`, `DocMemory.sync_directory()` computes the default prefix as `prefix or root.name`. For a valid relative directory path `.` (or `Path('.')`), `root.name` is the empty string, so `_clean_collection_prefix('')` raises `ValueError('prefix cannot be empty')` instead of syncing the current directory.

Syncing a relative directory such as `.` must resolve a non-empty default prefix from the real directory name; explicit prefix override, recursive/prune behavior, absolute paths and invalid path errors stay unchanged.
