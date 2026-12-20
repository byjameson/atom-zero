# doc_memory.add_file_result leaves a stale source when a synced file becomes duplicate

In `DocMemory.add_file_result` (`src/atomzero/doc_memory.py`), when
`dedupe_across_sources=True` and the new content hash matches another indexed
source, the function returns `skipped: True, duplicate_of: [...]` without
clearing any previously indexed copy under `indexed_source`. If
`sync_directory` had indexed `notes/b.txt` earlier with different text and the
file is later edited to duplicate `notes/a.txt`, old `notes/b.txt` chunks and
metadata stay in the index: they remain searchable, `source_evidence` returns
the old text, and `directory_status` immediately reports `changed=1`;
`sync_directory` cannot prune it because the file path still exists.

Replace the `if duplicates:` merge branch header so that before returning the
duplicate result it removes the stale indexed copy for `indexed_source`
(`self.forget(indexed_source)`, tolerating `SourceNotFound`), while fresh
duplicate skipping and unchanged-file sync behavior stay unchanged.
