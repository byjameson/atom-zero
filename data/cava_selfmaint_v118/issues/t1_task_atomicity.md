# evidence_files strips hidden-name and parent-relative path prefixes

`evidence_files` in `src/atomzero/aisc_coverage.py` extracts `.py` paths from
an AISC component's evidence text and normalizes Windows separators with
`match.replace("\\", "/")`. It then calls `.lstrip("./")`, which removes any
leading run of `.` and `/` characters rather than just a single `./` prefix.
As a result, evidence such as `.tools/check.py` becomes `tools/check.py`,
`.hidden.py` becomes `hidden.py`, and `../shared/tool.py` becomes
`shared/tool.py`. `component_coverage` then checks the wrong path and reports
real evidence as missing (or checks an unrelated file inside the project root).

Replace only the normalization step so separators still become `/`, but only a
leading `./` is removed as a path prefix. Leading dots that are part of hidden
file or directory names and parent-relative `../` prefixes must be preserved.
Keep the extraction regex, empty-evidence early return, deduplication, output
order and return type unchanged.
