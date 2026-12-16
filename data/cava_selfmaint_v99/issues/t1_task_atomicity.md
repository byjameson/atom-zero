# version_diff human output prints ~True instead of the changed-block count

`_render` in `src/atomzero/version_diff.py` formats the human summary line as
`~{summary['changed']} = {summary['unchanged']}`. `audit_document_diff` stores
the boolean "any change happened" flag under `summary['changed']` for backward
compatibility, so the rendered `~` field is `True` or `False` instead of a
number. For a one-paragraph replacement the CLI prints:

    similarity 0.000; +0 -0 ~True = 0

and for two identical paragraphs it prints `~False = 2`. The `~` position is
meant to count changed blocks, so the human output is misleading even though
the JSON summary and the `changes` list are correct.

In `_render`, replace only the `lines = [...]` assignment so the `~` field uses
the number of entries in `report["changes"]["changed"]` while the header,
similarity value, added/removed/unchanged counts, labels and JSON output stay
unchanged.
