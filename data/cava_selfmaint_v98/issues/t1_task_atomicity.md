# self_code_diff crashes in sorting when a finding omits line

`_validate_report` in `src/atomzero/self_code_diff.py` accepts a finding whose
`line` key is absent by defaulting `line = finding.get("line", 0)`,
and pairing also sorts absent lines as 0. However `_simple` builds the normalized output
dict with `finding.get(field)`, so an absent `line` becomes `None`. Later
`_sort` evaluates `int(item.get("line", 0))`; because the key exists with value
`None`, `int(None)` raises `TypeError` and `compare_reports` crashes for valid
reports containing a finding without `line` (for example a report finding JSON
object with only `kind`, `path` and `message`).

In `_simple`, replace only the return statement
`return {field: finding.get(field) for field in _FIELDS}` so the `line` field
defaults to `0` when missing while every other field and explicit numeric line
values are copied unchanged. Preserve validation errors for invalid line
values, stable-id and identity pairing, sorting, summary counts, CLI behavior
and report shape.
