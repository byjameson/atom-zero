# audit_document_diff overwrites the changed block count

`audit_document_diff` in `src/atomzero/version_diff.py` returns a summary
dict that assigns the key `changed` twice: once as
`"changed": len(diff["changed"])` and again as `"changed": changed`, where
`changed` is a boolean. The second assignment wins, so the documented
integer block count disappears; callers that read `summary["changed"]` as a
count (or compare it to an int) receive `True`/`False` instead. For two
changed blocks the report says `changed: True` and there is no way to read
the count of changed blocks.

Replace the selected `return { ... }` statement so the boolean flag keeps
the `changed` key and the block count is reported under a distinct integer
key (for example `changed_blocks`), with all other summary fields and the
report shape unchanged.
