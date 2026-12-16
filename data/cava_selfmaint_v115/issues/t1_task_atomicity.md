# verify_archive rejects forbidden content keys only at the top level

`verify_archive` in `src/atomzero/evaluation.py` is the validator used before
gate archive entries are written with `write_archive`; it is supposed to keep
the archive content-free. It computes
`forbidden = sorted(set(entry) & FORBIDDEN_ARCHIVE_KEYS)` on the entry mapping
only, so forbidden content-bearing keys such as `output`, `content`, `text`,
`query` or `answer` are rejected when they appear at the top level but not when
they appear inside nested mappings or lists. An entry whose check object
contains `checks[0]["output"] = "private output"` or
`checks[0]["meta"] = {"content": "secret content"}` passes validation with
`{"ok": True, "errors": []}`, and `write_archive` will accept and serialize it.

Replace the selected assignment statement (base line 218, selector needle
`forbidden = sorted(set(entry) & FORBIDDEN_ARCHIVE_KEYS)`) with a recursive
check over the whole `entry` mapping and any nested mappings/lists, collecting
the paths of every key whose name is in `FORBIDDEN_ARCHIVE_KEYS` into the
existing sorted `forbidden` list. Keep the existing error message and all other
checks unchanged (`entries` list/type validation, `version`, `gate_id`,
`checks`, entry count and error report shape). A valid entry produced by
`archive_report` must still verify as ok, a top-level forbidden key must still
be rejected, and nested forbidden keys such as `checks[0].output` or
`checks[0].meta.content` must also make `ok` false.
